import logging
from requests import RequestException
from bs4 import BeautifulSoup

from exceptions import ParserFindTagException, ConnectionError

logger = logging.getLogger(__name__)


def get_response(session, url, encoding='utf-8'):
    try:
        response = session.get(url)
        response.encoding = encoding
        return response
    except RequestException as e:
        raise ConnectionError(f'Ошибка соединения с {url}: {e}') from e


def find_tag(soup, tag, attrs=None):
    searched_tag = soup.find(tag, attrs=(attrs or {}))
    if searched_tag is None:
        error_msg = f'Не найден тег {tag} {attrs}'
        logging.error(error_msg, stack_info=True)
        raise ParserFindTagException(error_msg)
    return searched_tag


def get_soup(url, session, parser='lxml'):
    response = get_response(session, url)
    return BeautifulSoup(response.text, parser)
