import logging
import re
import sys
from urllib.parse import urljoin

import requests_cache
from tqdm import tqdm

from configs import configure_argument_parser, configure_logging
from constants import BASE_DIR, DOWNLOADS_DIR_NAME, MAIN_DOC_URL, PEP_URL
from exceptions import ParsingError, ResponseError
from outputs import control_output
from utils import find_tag, get_soup

logger = logging.getLogger(__name__)


def whats_new(session):
    """Парсинг страницы What's New."""
    whats_new_url = urljoin(MAIN_DOC_URL, 'whatsnew/')
    soup = get_soup(whats_new_url, session)

    main_div = soup.find('section', attrs={'id': 'what-s-new-in-python'})
    div_with_ul = main_div.find('div', attrs={'class': 'toctree-wrapper'})
    sections_by_python = div_with_ul.find_all('li',
                                              attrs={'class': 'toctree-l1'})

    results = [('Ссылка на статью', 'Заголовок', 'Редактор, автор')]
    errors = []
    for section in tqdm(sections_by_python, desc='Парсинг What\'s New'):
        version_a_tag = section.find('a')
        version_link = urljoin(whats_new_url, version_a_tag['href'])
        try:
            soup = get_soup(whats_new_url, session)
        except ConnectionError as e:
            errors.append(f'Пропущена итерация для {version_link}: {e}')
            continue
        h1 = soup.find('h1')
        dl = soup.find('dl')
        dl_text = dl.text.replace('\n', ' ') if dl else ''
        results.append((version_link, h1.text, dl_text))
    for error in errors:
        logging.warning(error)
    return results


def latest_versions(session):
    """Парсинг страницы с версиями Python."""
    soup = get_soup(MAIN_DOC_URL, session)
    sidebar = soup.find('div', {'class': 'sphinxsidebarwrapper'})
    if sidebar is None:
        raise Exception('Не найден блок sphinxsidebarwrapper')

    ul_tags = sidebar.find_all('ul')
    a_tags = []
    for ul in ul_tags:
        if 'All versions' in ul.text:
            a_tags = ul.find_all('a')
            break

    results = [('Ссылка на документацию', 'Версия', 'Статус')]
    pattern = r'Python (?P<version>\d\.\d+) \((?P<status>.*)\)'

    for a_tag in a_tags:
        link = a_tag['href']
        text_match = re.search(pattern, a_tag.text)
        if text_match:
            version, status = text_match.groups()
        else:
            version, status = a_tag.text, ''
        results.append((link, version, status))

    return results


def download(session):
    """Скачивает последний архив документации в формате HTML."""
    downloads_url = urljoin(MAIN_DOC_URL, 'download.html')
    soup = get_soup(downloads_url, session)
    main_tag = find_tag(soup, 'div', {'role': 'main'})
    table_tag = main_tag.find('table', {'class': 'docutils'})
    archive_tag = table_tag.find(
        'a', {'href': re.compile(r'.+docs-html\.zip$')}
    )
    pdf_a4_link = archive_tag['href']
    archive_url = urljoin(downloads_url, pdf_a4_link)
    filename = archive_url.split('/')[-1]
    downloads_dir = BASE_DIR / DOWNLOADS_DIR_NAME
    downloads_dir.mkdir(exist_ok=True)
    archive_path = downloads_dir / filename
    response = session.get(archive_url)

    with open(archive_path, 'wb') as file:
        file.write(response.content)

    logging.info(f'Архив был загружен и сохранён: {archive_path}')


def pep(session):
    """Режим парсинга PEP."""
    soup = get_soup(PEP_URL, session)
    table = soup.find('table', class_='peps')
    if table is None:
        error_msg = (f'Не найдена таблица с классом "peps" '
                     f'на странице {PEP_URL}')
        raise ParsingError(error_msg)

    rows = table.find_all('tr')[1:]
    status_counter = {}
    errors = []
    total_peps = 0

    for row in tqdm(rows, desc='Парсинг PEP', unit='PEP'):
        cells = row.find_all('td')

        if len(cells) < 2:
            errors.append('Пропущена строка: недостаточно ячеек')
            continue

        link = cells[0].find('a')
        if not link:
            errors.append('Пропущена строка: не нйдена ссыка в первой ячейке')
        status = cells[1].get_text(strip=True) if len(cells) > 1 else 'Unknown'
        status_counter[status] = status_counter.get(status, 0) + 1
        if sum(status_counter.values()) % 50 == 0:
            errors.append(f'Обработано {sum(status_counter.values())} PEP')
        pep_url = urljoin(PEP_URL, link['href'])
        try:
            actual_status = get_pep_status_from_page(session, pep_url)
            if actual_status:
                status_counter[actual_status] = (status_counter
                                                 .get(actual_status, 0) + 1)
            else:
                errors.append(f'Не удалось получить статус для {pep_url}')
        except Exception as e:
            errors.append(f'Ошибка при парсинге {pep_url}: {e}')
    total_peps = sum(status_counter.values())
    logger.info(f'Парсинг завершён. Всего PEP: {total_peps}',
                extra={'status_counts': status_counter})

    for error in errors:
        logging.warning(error)

    return {
        'status_counts': status_counter,
        'total': total_peps
    }


def get_pep_status_from_page(session, pep_url):
    """Получает статус PEP с его отдельной страницы."""
    soup = get_soup(pep_url, session)
    if soup is None:
        raise ResponseError(f'Не удалось получить страницу {pep_url}')

    status_section = soup.find('dt', string='Status:')
    if not status_section:
        raise ParsingError(f'Не найден тег dt с текстом "Status:" '
                           f'на странице {pep_url}')

    status_tag = status_section.find_next_sibling('dd')
    if not status_tag:
        raise ParsingError(f'Не найден тег dd после "Status:" '
                           f'на странице {pep_url}')
    return status_tag.text.strip()


MODE_TO_FUNCTION = {
        'whats-new': whats_new,
        'latest-versions': latest_versions,
        'download': download,
        'pep': pep,
    }


def main():
    """Основная функция."""
    configure_logging()

    try:
        logging.info('Парсер запущен!')
        available_modes = tuple(MODE_TO_FUNCTION.keys())
        arg_parser = configure_argument_parser(available_modes)
        args = arg_parser.parse_args()

        logging.info(f'Аргументы командной строки: {args}')
        session = requests_cache.CachedSession()
        if args.clear_cache:
            session.cache.clear()

        parser_mode = args.mode
        results = MODE_TO_FUNCTION[parser_mode](session)

        if results is not None:
            control_output(results, args)

        logging.info('Парсер завершил работу.')
    except ResponseError as e:
        logging.critical(f'Критическая ошибка сети: {e}')
        sys.exit(1)
    except ParsingError as e:
        logging.critical(f'Критическая ошибка парсинга: {e}')
        sys.exit(1)
    except Exception as e:
        logging.critical(f'Неожиданная ошибка: {e}', exc_info=True)
        sys.exit(1)


if __name__ == 'main':
    main()
