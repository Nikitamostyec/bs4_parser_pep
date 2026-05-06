# outputs.py - исправленная версия с датой в имени файла

from prettytable import PrettyTable
from pathlib import Path
import csv
from datetime import datetime

from constants import BASE_DIR


# Контроль вывода результатов парсинга
def control_output(results, cli_args):
    output = cli_args.output
    if output == 'pretty':
        pretty_output(results, cli_args.mode)
    elif output == 'file':
        file_output(results, cli_args)
    else:
        default_output(results, cli_args.mode)


# Вывод данных в терминал построчно.
def default_output(results, mode):
    if mode == 'pep' and isinstance(results, dict):
        # Для режима PEP - словарь со статусами
        print("\nСтатус          | Количество")
        print("-" * 30)
        for status, count in sorted(results.get('status_counts', {}).items()):
            print(f"{status:<15} | {count:>5}")
        print("-" * 30)
        print(f"{'Total':<15} | {results.get('total', 0):>5}")
    elif isinstance(results, list) and results:
        # Для остальных режимов - список
        for row in results:
            print(*row)


# Вывод данных в формате PrettyTable.
def pretty_output(results, mode):
    if mode == 'pep' and isinstance(results, dict):
        # Для PEP создаём таблицу из статусов
        table = PrettyTable()
        table.field_names = ["Статус", "Количество"]
        table.align = 'l'
        for status, count in sorted(results.get('status_counts', {}).items()):
            table.add_row([status, count])
        table.add_row(["Total", results.get('total', 0)])
        print(table)
    elif isinstance(results, list) and results:
        # Для остальных режимов
        table = PrettyTable()
        table.field_names = results[0]
        table.align = 'l'
        table.add_rows(results[1:])
        print(table)


# Создание директории с результатами парсинга.
def file_output(results, cli_args):
    results_dir = BASE_DIR / 'results'
    results_dir.mkdir(exist_ok=True)
    mode = cli_args.mode
    now = datetime.now()
    timestamp = now.strftime('%Y-%m-%d_%H-%M-%S')
    filename = f'{mode}_{timestamp}.csv'
    csv_path = results_dir / filename
    
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        if mode == 'pep' and isinstance(results, dict):
            writer.writerow(['Статус', 'Количество'])
            for status, count in sorted(results.get('status_counts', {}).items()):
                writer.writerow([status, count])
            writer.writerow(['Total', results.get('total', 0)])
        elif isinstance(results, list) and results:
            # Для whats-new и latest-versions
            writer.writerows(results)
    print(f'Результат сохранён в {csv_path}')