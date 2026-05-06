# main.py - исправленный код

import logging
import csv
import re
from pathlib import Path
from urllib.parse import urljoin

import requests_cache
from bs4 import BeautifulSoup
from tqdm import tqdm

from constants import BASE_DIR, MAIN_DOC_URL, PEP_URL
from configs import configure_argument_parser, configure_logging
from outputs import control_output
from utils import get_response, find_tag


def whats_new(session):
    """Парсинг страницы What's New"""
    whats_new_url = urljoin(MAIN_DOC_URL, 'whatsnew/')
    response = get_response(session, whats_new_url)
    if response is None:
        return []
    
    soup = BeautifulSoup(response.text, features='lxml')
    main_div = soup.find('section', attrs={'id': 'what-s-new-in-python'})
    div_with_ul = main_div.find('div', attrs={'class': 'toctree-wrapper'})
    sections_by_python = div_with_ul.find_all('li', attrs={'class': 'toctree-l1'})
    
    results = [('Ссылка на статью', 'Заголовок', 'Редактор, автор')]
    for section in tqdm(sections_by_python, desc='Парсинг What\'s New'):
        version_a_tag = section.find('a')
        version_link = urljoin(whats_new_url, version_a_tag['href'])
        response = get_response(session, version_link)
        if response is None:
            continue
        soup = BeautifulSoup(response.text, 'lxml')
        h1 = soup.find('h1')
        dl = soup.find('dl')
        dl_text = dl.text.replace('\n', ' ') if dl else ''
        results.append((version_link, h1.text, dl_text))
    
    return results


def latest_versions(session):
    """Парсинг страницы с версиями Python"""
    response = get_response(session, MAIN_DOC_URL)
    if response is None:
        return []
    
    soup = BeautifulSoup(response.text, 'lxml')
    sidebar = soup.find('div', {'class': 'sphinxsidebarwrapper'})
    if sidebar is None:
        return []
    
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
    response = get_response(session, downloads_url)

    if response is None:
        return

    soup = BeautifulSoup(response.text, 'lxml')
    main_tag = find_tag(soup, 'div', {'role': 'main'})
    table_tag = main_tag.find('table', {'class': 'docutils'})
    archive_tag = table_tag.find(
        'a', {'href': re.compile(r'.+docs-html\.zip$')}
    )
    pdf_a4_link = archive_tag['href']
    archive_url = urljoin(downloads_url, pdf_a4_link)
    filename = archive_url.split('/')[-1]
    downloads_dir = BASE_DIR / 'downloads'
    downloads_dir.mkdir(exist_ok=True)
    archive_path = downloads_dir / filename
    response = session.get(archive_url)

    with open(archive_path, 'wb') as file:
        file.write(response.content)

    logging.info(f'Архив был загружен и сохранён: {archive_path}')


def pep(session):
    """Режим парсинга PEP"""
    response = get_response(session, PEP_URL)
    if response is None:
        return {'status_counts': {}, 'total': 0}
    
    soup = BeautifulSoup(response.text, features='lxml')
    
    # Находим таблицу со списком PEP
    table = soup.find('table', class_='peps')
    if table is None:
        return {'status_counts': {}, 'total': 0}
    
    rows = table.find_all('tr')[1:]  # Пропускаем заголовок
    
    status_counter = {}
    total_peps = 0
    
    for row in rows:
        cells = row.find_all('td')
        if len(cells) < 2:
            continue
        
        link = cells[0].find('a')
        if not link:
            continue
        
        pep_url = urljoin(PEP_URL, link['href'])
        
        # Получаем статус со страницы PEP
        actual_status = get_pep_status_from_page(session, pep_url)
        
        if actual_status:
            status_counter[actual_status] = status_counter.get(actual_status, 0) + 1
            total_peps += 1
    
    return {
        'status_counts': status_counter,
        'total': total_peps
    }

def get_pep_status_from_page(session, pep_url):
    """Получает статус PEP с его отдельной страницы"""
    try:
        response = get_response(session, pep_url)
        if response is None:
            return None
        soup = BeautifulSoup(response.text, features='lxml')
        status_section = soup.find('dt', string='Status:')
        if not status_section:
            return None
        status_tag = status_section.find_next_sibling('dd')
        if not status_tag:
            return None
        return status_tag.text.strip()
    except Exception as e:
        logging.error(f'Ошибка при парсинге {pep_url}: {e}')
        return None


# Функция parse_pep_mode оставлена для совместимости, но не используется
def parse_pep_mode(args):
    """Заглушка для совместимости - используйте pep()."""
    pass


MODE_TO_FUNCTION = {
        'whats-new': whats_new,
        'latest-versions': latest_versions,
        'download': download,
        'pep': pep,
    }


def main():
    """Основная функция."""
    configure_logging()
    logging.info('Парсер запущен!')

    arg_parser = configure_argument_parser(('whats-new',
                                            'latest-versions',
                                            'download', 'pep'))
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


if __name__ == 'main':
    main()
