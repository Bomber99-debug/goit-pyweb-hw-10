import pickle
from abc import ABCMeta, abstractmethod
from collections import UserDict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from rich import print


@dataclass
class Field:
    """Базовий клас для полів контакту."""

    value: str

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    """Поле імені контакту."""

    pass


@dataclass
class Phone(Field):
    """Поле телефону з валідацією."""

    def __post_init__(self) -> None:
        if len(self.value) != 10 or not self.value.isdigit():
            raise ValueError(f"Phone number '{self.value}' is not valid")


@dataclass
class Birthday(Field):
    """Поле дня народження у форматі DD.MM.YYYY."""

    def __post_init__(self) -> None:
        try:
            datetime.strptime(self.value, "%d.%m.%Y")
        except ValueError as err:
            raise ValueError("Invalid date format. Use DD.MM.YYYY") from err


class Record:
    """Окремий контакт: ім'я, телефони, день народження."""

    def __init__(self, name: str):
        self.name: Name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, value: str) -> None:
        """Додає телефон до списку, якщо такого номера ще немає."""
        if self.find_phone(value) is None:
            self.phones.append(Phone(value))
        else:
            raise ValueError("Phone number already exists.")

    def remove_phone(self, value: str | Phone) -> None:
        """Видаляє телефон за рядком або об'єктом Phone."""
        if isinstance(value, str):
            value_phone = self.find_phone(value)
        else:
            value_phone = value

        if value_phone is not None:
            self.phones.remove(value_phone)

    def edit_phone(self, value: str, replace: str) -> None:
        """Замінює існуючий телефон на новий."""
        phone_obj = self.find_phone(value)

        if phone_obj:
            self.add_phone(replace)
            self.remove_phone(phone_obj)
        else:
            raise ValueError(
                f"[bold u red]The phone number '{value}' "
                f"is not in the contact's phone list[/bold u red]"
            )

    def find_phone(self, value: str) -> Optional[Phone]:
        """Повертає об'єкт Phone або None."""
        return next((i for i in self.phones if i.value == value), None)

    def add_birthday(self, date: str) -> None:
        """Додає день народження контакту."""
        self.birthday = Birthday(date)

    @property
    def find_birthday(self) -> str:
        """Повертає дату народження контакту."""
        if self.birthday:
            return self.birthday.value
        else:
            raise AttributeError(
                "[bold u red]Birthday is not set for this contact[/bold u red]"
            )


class AddressBook(UserDict):
    """Колекція контактів."""

    def show_all(self) -> "AddressBook":
        return self

    def add_record(self, value: Record) -> None:
        """Додає контакт до телефонної книги."""
        self.data[value.name.value] = value

    def find(self, value: str) -> Record:
        """Повертає контакт за ім'ям."""
        return self.data[value]

    def delete(self, value: str) -> None:
        """Видаляє контакт за ім'ям."""
        if value in self.data:
            del self.data[value]
        else:
            raise ValueError(
                f"[bold u red]Name '{value}' is not found in AddressBook[/bold u red]"
            )

    def get_upcoming_birthdays(self) -> List[str]:
        """Повертає список днів народження на наступні 7 днів."""

        def find_next_weekday(start_date, weekday: int):
            return start_date + timedelta((weekday - start_date.weekday()) % 7 or 7)

        def adjust_for_weekend(birthday):
            weekday = birthday.weekday()
            if weekday >= 5:
                birthday = find_next_weekday(birthday, 0)
            return birthday

        upcoming_birthdays: List[str] = []
        today = datetime.today().date()

        for k in self.data.values():
            try:
                birthday_date = datetime.strptime(k.find_birthday, "%d.%m.%Y").date()
            except AttributeError:
                continue

            birthday_this_year = birthday_date.replace(year=today.year)

            if birthday_this_year > today:
                birthday_day = (birthday_this_year - today).days

                if birthday_day <= 7:
                    birthday_this_year = adjust_for_weekend(birthday_this_year)
                    upcoming_birthdays.append(str(birthday_this_year))

        if upcoming_birthdays:
            return upcoming_birthdays
        else:
            raise AttributeError("[bold u red]No birthdays found[/bold u red]")

    def save_data(self, filename: str = "addressbook.pkl") -> None:
        """Серіалізує телефонну книгу у файл."""
        with open(filename, "wb") as file:
            pickle.dump(self, file)

    @classmethod
    def load_data(cls, filename: str = "addressbook.pkl") -> "AddressBook":
        """Десеріалізує телефонну книгу з файлу або повертає порожню."""
        try:
            with open(filename, "rb") as file:
                return pickle.load(file)
        except (FileNotFoundError, EOFError):
            return cls()
        except pickle.UnpicklingError:
            print(
                "[bold u red]Data file is corrupted. "
                "Creating new AddressBook.[/bold u red]"
            )
            return cls()


class View(metaclass=ABCMeta):
    @abstractmethod
    def show(self, result: tuple[str, Any]) -> None:
        pass


class ConsoleView(View):
    def show(self, result: tuple[str, Any]) -> None:
        result_type, data = result
        result_handlers: Dict[str, Callable[[Any], None]] = {
            "message": self._message,
            "record": self._record,
            "records": self._records,
            "birthdays": self._birthdays,
            "find_birthday": self._find_birthday,
        }

        method = result_handlers.get(result_type)

        if method is not None:
            method(data)
        else:
            self._unknown(result_type)

    def _unknown(self, result_type: str) -> None:
        print(f"[bold u red]Unknown result type: {result_type}[/bold u red]")

    def _message(self, data: str) -> None:
        print(data)

    def _record(self, data: Record) -> None:
        print(", ".join(i.value for i in data.phones))

    def _records(self, data: AddressBook) -> None:
        for v in data.values():
            print(
                f"[blue]Name[/blue]: [orang]{v.name}[/orang], "
                f"[blue]Phones[/blue]: {', '.join(i.value for i in v.phones)}, "
                f"[blue]Birthday[/blue] {v.birthday or '-'}"
            )

    def _birthdays(self, data: list[str]) -> None:
        print(", ".join(i for i in data))

    def _find_birthday(self, data: str) -> None:
        print(data)
