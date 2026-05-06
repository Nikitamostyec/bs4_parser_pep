class ParserFindTagException(Exception):
    """Вызывается, когда парсер не может найти тег."""


class ResponseError(ParserFindTagException):
    """Ошибка получения ответа от сервера."""


class ParsingError(ParserFindTagException):
    """Ошибка при парсинге страницы."""


class ConnectionError(Exception):
    """Ошибка соединения с сервером."""
