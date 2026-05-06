# Проект парсинга PEP

Парсер документации Python и статусов PEP с официального сайта python.org.

## Описание

Проект предоставляет инструменты для:
- Парсинга страницы "What's New" — получение списка изменений в новых версиях Python
- Сбора информации о статусах PEP (Python Enhancement Proposals)
- Скачивания архива с HTML-документацией
- Вывода результатов в читаемом формате (pretty) или в виде файла

## Технологии

- Python 3.9+
- BeautifulSoup4 — парсинг HTML
- requests — HTTP-запросы
- tqdm — отображение прогресса
- argparse — обработка аргументов командной строки

## Установка

- git clone <repository-url>
- cd bs4_parser_pep
- pip install -r requirements.txt

## Использование

### Режимы работы

- python main.py whats-new
- python main.py latest-versions
- python main.py download
- python main.py pep

### Дополнительные опции

- python main.py pep -o pretty
- python main.py pep -o file
- python main.py pep -c

## Автор

**Мостынец Никита Витальевич**