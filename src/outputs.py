import csv
from datetime import datetime

from prettytable import PrettyTable

from constants import BASE_DIR, RESULTS_DIR_NAME, OUTPUT_PRETTY, OUTPUT_FILE


def control_output(results, cli_args):
    output = cli_args.output
    if output == OUTPUT_PRETTY:
        pretty_output(results, cli_args.mode)
    elif output == OUTPUT_FILE:
        file_output(results, cli_args)
    else:
        default_output(results, cli_args.mode)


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


def pretty_output(results, mode):
    if mode == 'pep' and isinstance(results, dict):
        table = PrettyTable()
        table.field_names = ["Статус", "Количество"]
        table.align = 'l'
        for status, count in sorted(results.get('status_counts', {}).items()):
            table.add_row([status, count])
        table.add_row(["Total", results.get('total', 0)])
        print(table)
    elif isinstance(results, list) and results:
        table = PrettyTable()
        table.field_names = results[0]
        table.align = 'l'
        table.add_rows(results[1:])
        print(table)


def file_output(results, cli_args):
    results_dir = BASE_DIR / RESULTS_DIR_NAME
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
            for status, count in sorted(results.get('status_counts',
                                                    {}).items()):
                writer.writerow([status, count])
            writer.writerow(['Total', results.get('total', 0)])
        elif isinstance(results, list) and results:
            writer.writerows(results)
    print(f'Результат сохранён в {csv_path}')
