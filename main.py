from functools import wraps
from typing import Any, Callable, Dict, Tuple

from rich import print

from classes import AddressBook, ConsoleView, Record


def input_error(func: Callable[..., tuple[str, Any]]) -> Callable[..., tuple[str, Any]]:
    """Декоратор для обробки типових помилок введення."""

    @wraps(func)
    def inner(*args: Any, **kwargs: Any) -> tuple[str, Any]:
        try:
            return func(*args, **kwargs)
        except ValueError as err:
            return ("message", "[bold u red]" + str(err) + "[/bold u red]")
        except KeyError as err:
            return (
                "message",
                f"[bold u red]Contact '{err.args[0]}' not found.[/bold u red]",
            )
        except IndexError:
            return ("message", "[bold u red]Missing arguments.[/bold u red]")
        except AttributeError as err:
            return ("message", "[bold u red]" + str(err) + "[/bold u red]")

    return inner


def parse_input(user_input: str) -> Tuple[str, ...]:
    """Розбирає введений рядок на команду та аргументи."""
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


def validate_args(args: list[str], nums: int) -> list[str]:
    """Перевіряє точну кількість аргументів для команди."""
    if len(args) == nums:
        return args
    else:
        raise ValueError("Invalid number of arguments.")


@input_error
def add_contact(args: list[str], contacts: AddressBook) -> tuple[str, str]:
    """Додає новий контакт або номер до існуючого."""
    name, phone = validate_args(args, 2)

    try:
        record = contacts.find(name)
        record.add_phone(phone)
        return ("message", "Contact updated.")
    except KeyError:
        record = Record(name)
        record.add_phone(phone)
        contacts.add_record(record)
        return ("message", "Contact added.")


@input_error
def change_contact(args: list[str], contacts: AddressBook) -> tuple[str, str]:
    """Змінює існуючий номер телефону."""
    name, old_phone, new_phone = validate_args(args, 3)
    record = contacts.find(name)
    record.edit_phone(old_phone, new_phone)
    return ("message", "Contact updated.")


@input_error
def show_phone(args: list[str], contacts: AddressBook) -> tuple[str, Record]:
    """Показує телефони контакту."""
    name = validate_args(args, 1)[0]
    record = contacts.find(name)
    return ("record", record)


@input_error
def birthday(_: list[str], contacts: AddressBook) -> tuple[str, list[str]]:
    """Повертає дні народження на наступні 7 днів."""
    birthday_days = contacts.get_upcoming_birthdays()
    return ("birthdays", birthday_days)


@input_error
def add_birthday(args: list[str], contacts: AddressBook) -> tuple[str, str]:
    """Додає або оновлює день народження контакту."""
    name, date = validate_args(args, 2)
    record = contacts.find(name)

    record.add_birthday(date)
    return ("message", "Birthday updated.")


@input_error
def show_birthday(args: list[str], contacts: AddressBook) -> tuple[str, str]:
    """Показує день народження контакту."""
    name = validate_args(args, 1)[0]
    record = contacts.find(name)

    return ("find_birthday", record.find_birthday)


@input_error
def show_all(_: list[str], contacts: AddressBook) -> tuple[str, AddressBook]:
    """Повертає всі записи телефонної книги."""
    return ("records", contacts.show_all())


def save_data(filename: str, contacts: AddressBook) -> None:
    """Зберігає телефонну книгу у файл."""
    contacts.save_data(filename)


def load_data(filename: str) -> AddressBook:
    """Завантажує телефонну книгу з файлу або створює порожню."""
    return AddressBook.load_data(filename)


def main() -> None:
    """Точка входу програми."""
    book = load_data("addressbook.pkl")
    view = ConsoleView()

    COMMANDS: Dict[str, Callable[[list[str], AddressBook], tuple[str, Any]]] = {
        "add": add_contact,
        "change": change_contact,
        "phone": show_phone,
        "all": show_all,
        "add-birthday": add_birthday,
        "show-birthday": show_birthday,
        "birthdays": birthday,
    }

    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")

        if not user_input:
            view.show(("message", "Please enter a command."))
            continue

        command, *args = parse_input(user_input)

        if command in ["close", "exit"]:
            save_data("addressbook.pkl", book)
            view.show(("message", "[green]Good bye![/green]"))
            break
        elif command == "hello":
            view.show(("message", "[green]How can I help you?[/green]"))
        elif command in COMMANDS:
            result = COMMANDS[command](args, book)
            view.show(result)
        else:
            view.show(("message", "[bold u red]Invalid command.[/bold u red]"))


if __name__ == "__main__":
    main()
