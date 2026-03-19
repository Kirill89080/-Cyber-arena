import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import datetime
import random
import os
import csv
import threading
import time
import re
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum


# ========== VALIDATION CLASSES ==========
class Validator:
    """Класс для валидации ввода"""

    @staticmethod
    def validate_positive_integer(value: str, min_val: int = 1, max_val: int = 1000000) -> Tuple[
        bool, Optional[int], str]:
        """Проверка на положительное целое число"""
        try:
            if not value or value.strip() == "":
                return False, None, "Поле не может быть пустым"

            num = int(value.strip())
            if num < min_val:
                return False, None, f"Значение должно быть не меньше {min_val}"
            if num > max_val:
                return False, None, f"Значение должно быть не больше {max_val}"

            return True, num, ""
        except ValueError:
            return False, None, "Введите целое число"

    @staticmethod
    def validate_float(value: str, min_val: float = 0, max_val: float = 1000000) -> Tuple[bool, Optional[float], str]:
        """Проверка на число с плавающей точкой"""
        try:
            if not value or value.strip() == "":
                return False, None, "Поле не может быть пустым"

            # Заменяем запятую на точку
            value = value.strip().replace(',', '.')
            num = float(value)

            if num < min_val:
                return False, None, f"Значение должно быть не меньше {min_val}"
            if num > max_val:
                return False, None, f"Значение должно быть не больше {max_val}"

            return True, num, ""
        except ValueError:
            return False, None, "Введите число"

    @staticmethod
    def validate_not_empty(value: str, field_name: str = "Поле") -> Tuple[bool, str, str]:
        """Проверка на пустую строку"""
        if not value or not value.strip():
            return False, "", f"{field_name} не может быть пустым"
        return True, value.strip(), ""

    @staticmethod
    def validate_length(value: str, min_len: int = 1, max_len: int = 100, field_name: str = "Поле") -> Tuple[
        bool, str, str]:
        """Проверка длины строки"""
        is_valid, cleaned, error = Validator.validate_not_empty(value, field_name)
        if not is_valid:
            return False, "", error

        cleaned = cleaned.strip()
        if len(cleaned) < min_len:
            return False, "", f"{field_name} должно содержать минимум {min_len} символов"
        if len(cleaned) > max_len:
            return False, "", f"{field_name} должно содержать максимум {max_len} символов"

        return True, cleaned, ""

    @staticmethod
    def validate_date(value: str) -> Tuple[bool, Optional[str], str]:
        """Проверка формата даты ГГГГ-ММ-ДД"""
        try:
            if not value or value.strip() == "":
                return False, None, "Дата не может быть пустой"

            date_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
            if not date_pattern.match(value.strip()):
                return False, None, "Дата должна быть в формате ГГГГ-ММ-ДД"

            year, month, day = map(int, value.strip().split('-'))
            datetime.date(year, month, day)  # Проверка корректности даты

            return True, value.strip(), ""
        except ValueError:
            return False, None, "Некорректная дата"

    @staticmethod
    def validate_tag(value: str) -> Tuple[bool, str, str]:
        """Проверка тега команды (2-5 заглавных букв)"""
        is_valid, cleaned, error = Validator.validate_length(value, 2, 5, "Тег")
        if not is_valid:
            return False, "", error

        tag_pattern = re.compile(r'^[A-Z0-9]{2,5}$')
        if not tag_pattern.match(cleaned.upper()):
            return False, "", "Тег должен содержать 2-5 заглавных букв или цифр"

        return True, cleaned.upper(), ""

    @staticmethod
    def validate_country(value: str) -> Tuple[bool, str, str]:
        """Проверка названия страны"""
        return Validator.validate_length(value, 2, 50, "Страна")

    @staticmethod
    def validate_player_name(value: str) -> Tuple[bool, str, str]:
        """Проверка имени игрока"""
        if not value or value.strip() == "":
            return True, "Игрок", ""  # Разрешаем пустые имена, но заменяем на дефолтные

        is_valid, cleaned, error = Validator.validate_length(value, 2, 30, "Имя игрока")
        if not is_valid:
            return False, "", error

        # Проверка на допустимые символы
        name_pattern = re.compile(r'^[a-zA-Zа-яА-Я0-9\s\-_]+$')
        if not name_pattern.match(cleaned):
            return False, "", "Имя игрока содержит недопустимые символы"

        return True, cleaned, ""


# ========== DATA CLASSES ==========
class TournamentStatus(Enum):
    REGISTRATION = "registration"
    ACTIVE = "active"
    SCHEDULED = "scheduled"
    FINISHED = "finished"


@dataclass
class Tournament:
    id: str
    name: str
    game: str
    format: str
    max_teams: int
    prize: int
    start_date: str
    end_date: str
    status: TournamentStatus
    teams: List[str]
    description: str
    matches: List[Dict]
    bracket: Dict
    rules: str
    organizer: str

    def to_dict(self):
        data = asdict(self)
        data['status'] = self.status.value
        return data


@dataclass
class Team:
    id: str
    name: str
    tag: str
    country: str
    rating: int
    players: List[str]
    wins: int
    losses: int
    tournaments: List[str]
    created_date: str

    def to_dict(self):
        return asdict(self)


# ========== VALIDATED ENTRY WIDGET ==========
class ValidatedEntry(tk.Frame):
    """Виджет поля ввода с валидацией"""

    def __init__(self, parent, label="", validation_type="text", required=True,
                 min_val=None, max_val=None, field_name=None, **kwargs):
        super().__init__(parent, bg=parent['bg'])

        self.validation_type = validation_type
        self.required = required
        self.min_val = min_val
        self.max_val = max_val
        self.field_name = field_name or label
        self.error_message = ""
        self.is_valid = True

        # Создаем метку
        if label:
            self.label = tk.Label(self, text=label,
                                  font=('Arial', 11),
                                  bg=self['bg'],
                                  fg='#EBEFF3',
                                  anchor='w')
            self.label.pack(fill='x', pady=(0, 2))

        # Создаем фрейм для поля ввода и индикатора ошибки
        input_frame = tk.Frame(self, bg=self['bg'])
        input_frame.pack(fill='x')

        # Поле ввода
        self.entry = tk.Entry(input_frame, bg='#232828', fg='#EBEFF3',
                              font=('Arial', 11), bd=0, insertbackground='#EBEFF3',
                              **kwargs)
        self.entry.pack(side='left', fill='x', expand=True, ipady=8)

        # Индикатор ошибки
        self.error_indicator = tk.Label(input_frame, text="", font=('Arial', 12, 'bold'),
                                        bg=input_frame['bg'], fg='#FF3B3B')
        self.error_indicator.pack(side='right', padx=(5, 0))

        # Метка с сообщением об ошибке
        self.error_label = tk.Label(self, text="", font=('Arial', 9),
                                    bg=self['bg'], fg='#FF3B3B', anchor='w', wraplength=350)
        self.error_label.pack(fill='x', pady=(2, 5))

        # Привязываем события валидации
        self.entry.bind('<FocusOut>', self.validate)
        self.entry.bind('<KeyRelease>', self.on_key_release)

    def get(self):
        """Получить значение поля"""
        return self.entry.get()

    def set(self, value):
        """Установить значение поля"""
        self.entry.delete(0, tk.END)
        self.entry.insert(0, str(value))
        self.validate()

    def on_key_release(self, event):
        """Обработка ввода с клавиатуры"""
        if self.validation_type == "integer":
            # Фильтруем ввод, оставляя только цифры
            value = self.entry.get()
            filtered = ''.join(c for c in value if c.isdigit())
            if value != filtered:
                self.entry.delete(0, tk.END)
                self.entry.insert(0, filtered)

    def validate(self, event=None):
        """Валидация поля"""
        value = self.entry.get()

        # Проверка на пустое поле
        if self.required and not value.strip():
            self.show_error("Поле не может быть пустым")
            return False

        # Если поле не обязательное и пустое, считаем валидным
        if not self.required and not value.strip():
            self.clear_error()
            return True

        # Валидация по типу
        if self.validation_type == "integer":
            is_valid, num, error = Validator.validate_positive_integer(
                value,
                self.min_val or 1,
                self.max_val or 1000000
            )
            if not is_valid:
                self.show_error(error)
                return False

        elif self.validation_type == "float":
            is_valid, num, error = Validator.validate_float(
                value,
                self.min_val or 0,
                self.max_val or 1000000
            )
            if not is_valid:
                self.show_error(error)
                return False

        elif self.validation_type == "date":
            is_valid, date, error = Validator.validate_date(value)
            if not is_valid:
                self.show_error(error)
                return False

        elif self.validation_type == "tag":
            is_valid, tag, error = Validator.validate_tag(value)
            if not is_valid:
                self.show_error(error)
                return False

        elif self.validation_type == "country":
            is_valid, country, error = Validator.validate_country(value)
            if not is_valid:
                self.show_error(error)
                return False

        elif self.validation_type == "text":
            is_valid, text, error = Validator.validate_length(
                value,
                self.min_val or 1,
                self.max_val or 100,
                self.field_name
            )
            if not is_valid:
                self.show_error(error)
                return False

        self.clear_error()
        return True

    def show_error(self, message):
        """Показать ошибку"""
        self.error_message = message
        self.error_label.config(text=message)
        self.error_indicator.config(text="⚠")
        self.is_valid = False

    def clear_error(self):
        """Очистить ошибку"""
        self.error_message = ""
        self.error_label.config(text="")
        self.error_indicator.config(text="")
        self.is_valid = True

    def is_valid_field(self):
        """Проверить валидность поля"""
        return self.validate()


# ========== AUTOMATION CLASSES ==========
class AutoSaver:
    """Класс для автоматического сохранения данных"""

    def __init__(self, app, interval_minutes=5):
        self.app = app
        self.interval = interval_minutes * 60
        self.running = False
        self.thread = None

    def start(self):
        """Запуск автосохранения"""
        self.running = True
        self.thread = threading.Thread(target=self._save_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """Остановка автосохранения"""
        self.running = False

    def _save_loop(self):
        """Цикл автосохранения"""
        while self.running:
            time.sleep(self.interval)
            if self.app.data_modified:
                try:
                    self.app.save_data_backup()
                    self.app.data_modified = False
                except Exception as e:
                    print(f"Ошибка автосохранения: {e}")

    def save_now(self):
        """Немедленное сохранение"""
        try:
            self.app.save_data()
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные: {str(e)}")


class DataManager:
    """Менеджер данных приложения"""

    def __init__(self):
        self.data_file = "tournament_data.json"
        self.backup_dir = "backups"
        self.ensure_backup_dir()

    def ensure_backup_dir(self):
        """Создание директории для бэкапов"""
        try:
            if not os.path.exists(self.backup_dir):
                os.makedirs(self.backup_dir)
        except Exception as e:
            print(f"Ошибка создания директории бэкапов: {e}")

    def generate_backup_name(self):
        """Генерация имени файла бэкапа"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"backup_{timestamp}.json"

    def save_data(self, data, filename=None):
        """Сохранение данных"""
        if filename is None:
            filename = self.data_file

        try:
            # Создаем резервную копию существующего файла
            if os.path.exists(filename):
                backup_name = os.path.join(self.backup_dir,
                                           f"auto_backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                try:
                    with open(filename, 'r', encoding='utf-8') as f_old:
                        old_data = f_old.read()
                    with open(backup_name, 'w', encoding='utf-8') as f_backup:
                        f_backup.write(old_data)
                except:
                    pass  # Если не удалось создать бэкап, продолжаем

            save_data = {
                'tournaments': [t.to_dict() if hasattr(t, 'to_dict') else t
                                for t in data['tournaments']],
                'teams': [t.to_dict() if hasattr(t, 'to_dict') else t
                          for t in data['teams']],
                'last_save': datetime.datetime.now().isoformat(),
                'version': '2.0'
            }

            # Сохраняем во временный файл сначала
            temp_file = filename + ".tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)

            # Затем переименовываем (это атомарная операция на большинстве ОС)
            if os.path.exists(filename):
                os.remove(filename)
            os.rename(temp_file, filename)

            return True
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
            return False

    def load_data(self):
        """Загрузка данных"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                tournaments = []
                for t in data.get('tournaments', []):
                    try:
                        tournament = Tournament(
                            id=t['id'],
                            name=t['name'],
                            game=t['game'],
                            format=t['format'],
                            max_teams=t['max_teams'],
                            prize=t['prize'],
                            start_date=t['start_date'],
                            end_date=t['end_date'],
                            status=TournamentStatus(t['status']),
                            teams=t['teams'],
                            description=t.get('description', ''),
                            matches=t.get('matches', []),
                            bracket=t.get('bracket', {}),
                            rules=t.get('rules', ''),
                            organizer=t.get('organizer', 'Cyber Arena')
                        )
                        tournaments.append(tournament)
                    except Exception as e:
                        print(f"Ошибка загрузки турнира: {e}")

                teams = []
                for tm in data.get('teams', []):
                    try:
                        team = Team(
                            id=tm['id'],
                            name=tm['name'],
                            tag=tm['tag'],
                            country=tm['country'],
                            rating=tm['rating'],
                            players=tm['players'],
                            wins=tm['wins'],
                            losses=tm['losses'],
                            tournaments=tm.get('tournaments', []),
                            created_date=tm.get('created_date', datetime.datetime.now().strftime("%Y-%m-%d"))
                        )
                        teams.append(team)
                    except Exception as e:
                        print(f"Ошибка загрузки команды: {e}")

                return {
                    'tournaments': tournaments,
                    'teams': teams
                }
        except Exception as e:
            print(f"Ошибка загрузки файла: {e}")
            messagebox.showerror("Ошибка загрузки",
                                 f"Не удалось загрузить данные из файла.\n"
                                 f"Ошибка: {str(e)}\n\n"
                                 f"Будут загружены тестовые данные.")

        return {'tournaments': [], 'teams': []}

    def export_to_csv(self, data, filepath):
        """Экспорт в CSV"""
        try:
            tournaments_file = filepath.replace('.csv', '_tournaments.csv')
            with open(tournaments_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Название', 'Дисциплина', 'Формат', 'Макс команд',
                                 'Приз', 'Статус', 'Дата начала', 'Дата окончания'])
                for t in data['tournaments']:
                    tournament = t.to_dict() if hasattr(t, 'to_dict') else t
                    writer.writerow([
                        tournament['id'],
                        tournament['name'],
                        tournament['game'],
                        tournament['format'],
                        tournament['max_teams'],
                        tournament['prize'],
                        tournament['status'],
                        tournament['start_date'],
                        tournament['end_date']
                    ])

            teams_file = filepath.replace('.csv', '_teams.csv')
            with open(teams_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Название', 'Тег', 'Страна', 'Рейтинг',
                                 'Победы', 'Поражения', 'Игроки'])
                for tm in data['teams']:
                    team = tm.to_dict() if hasattr(tm, 'to_dict') else tm
                    writer.writerow([
                        team['id'],
                        team['name'],
                        team['tag'],
                        team['country'],
                        team['rating'],
                        team['wins'],
                        team['losses'],
                        '; '.join(team['players'])
                    ])

            return tournaments_file, teams_file
        except Exception as e:
            raise Exception(f"Ошибка экспорта: {str(e)}")


# ========== MAIN APPLICATION ==========
class TournamentMasterPro:
    def __init__(self, root):
        self.root = root
        self.root.title("Cyber Arena")
        self.root.geometry("1600x900")

        # Инициализация менеджера данных
        self.data_manager = DataManager()
        self.data_modified = False

        # Цветовая палитра
        self.colors = {
            'primary': '#FF5500',
            'primary_dark': '#E14A00',
            'primary_light': '#FF5500',
            'primary_lighter': '#FF7D00',
            'neutral_darkest': '#141616',
            'neutral_darker': '#0A0C0C',
            'neutral_dark': '#232828',
            'neutral': '#323838',
            'neutral_light': '#EBEFF3',
            'neutral_lighter': '#F5F8FA',
            'neutral_lightest': '#E1E5E9',
            'neutral_lightest2': '#D7DBDF',
            'accent': '#FF5500',
            'accent_secondary': '#E14A00',
            'accent_light': '#FF5500',
            'accent_lighter': '#FF7D00',
            'success': '#00A600',
            'warning': '#FFD400',
            'danger': '#FF3B3B',
            'info': '#00B8FF',
            'bg_dark': '#141616',
            'bg_medium': '#232828',
            'bg_light': '#323838',
            'sidebar_bg': '#0A0C0C',
            'card_bg': '#232828',
            'text_primary': '#EBEFF3',
            'text_secondary': '#D7DBDF',
            'text_muted': '#A0A4A8',
            'border': '#323838',
            'match_bg': '#2A2E2E',
            'match_winner': '#00A600',
            'match_loser': '#FF3B3B',
            'button_active': '#FF5500',
            'button_hover': '#FF6900',
            'button_default': '#323838',
            'button_text': '#FFFFFF',
            'error_bg': '#FF3B3B20',
            'error_fg': '#FF3B3B'
        }

        self.root.configure(bg=self.colors['bg_dark'])

        # Настройка стилей
        self.setup_widget_styles()

        # Данные
        self.load_data()
        self.current_tournament = None
        self.current_page = None
        self.selected_teams_for_tournament = []

        # Инициализация автосейвера
        self.auto_saver = AutoSaver(self)

        # Интерфейс
        self.setup_ui()

        # Запуск автосохранения
        self.auto_saver.start()

        # Сохранение при закрытии
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def load_data(self):
        """Загрузка данных из файла"""
        try:
            data = self.data_manager.load_data()
            self.tournaments = data['tournaments']
            self.teams = data['teams']
        except Exception as e:
            messagebox.showerror("Ошибка загрузки",
                                 f"Произошла ошибка при загрузке данных: {str(e)}\n\n"
                                 f"Будут загружены тестовые данные.")
            self.tournaments = []
            self.teams = []

        # Если данных нет, загружаем тестовые
        if not self.tournaments and not self.teams:
            self.load_sample_data()

    def load_sample_data(self):
        """Загрузка тестовых данных"""
        try:
            self.teams = [
                Team(
                    id='TM001',
                    name='Team Vitality',
                    tag='VIT',
                    country='Франция',
                    rating=2950,
                    players=['apEX', 'ropz', 'ZywOo', 'flameZ', 'mezii'],
                    wins=78,
                    losses=22,
                    tournaments=['BLAST Premier World Final 2026', 'ESL Pro League Season 21'],
                    created_date='2026-01-10'
                ),
                Team(
                    id='TM002',
                    name='Team Falcons',
                    tag='FLCN',
                    country='Саудовская Аравия',
                    rating=2900,
                    players=['NiKo', 'TeSeS', 'm0NESY', 'kyxsan', 'kyousuke'],
                    wins=72,
                    losses=25,
                    tournaments=['Gamers8 2026', 'BLAST Premier Spring 2026'],
                    created_date='2026-02-15'
                ),
                Team(
                    id='TM003',
                    name='Team Spirit',
                    tag='SPIRIT',
                    country='Россия',
                    rating=2880,
                    players=['zont1x', 'sh1ro', 'tN1R', 'donk', 'magixx'],
                    wins=70,
                    losses=28,
                    tournaments=['PGL Major Copenhagen 2026', 'IEM Katowice 2026'],
                    created_date='2026-01-20'
                ),
                Team(
                    id='TM004',
                    name='NAVI',
                    tag='NAVI',
                    country='Украина',
                    rating=2850,
                    players=['s1mple', 'b1t', 'Aleksib', 'jL', 'iM'],
                    wins=68,
                    losses=30,
                    tournaments=['BLAST Premier Fall 2026', 'IEM Cologne 2026'],
                    created_date='2026-01-05'
                ),
                Team(
                    id='TM005',
                    name='FaZe Clan',
                    tag='FaZe',
                    country='США',
                    rating=2800,
                    players=['rain', 'broky', 'ropz', 'Twistzz', 'karrigan'],
                    wins=65,
                    losses=35,
                    tournaments=['IEM Cologne 2026', 'BLAST Premier Fall 2026'],
                    created_date='2026-01-15'
                ),
                Team(
                    id='TM006',
                    name='G2 Esports',
                    tag='G2',
                    country='Европа',
                    rating=2750,
                    players=['huNter-', 'NiKo', 'm0NESY', 'jks', 'HooXi'],
                    wins=62,
                    losses=38,
                    tournaments=['IEM Katowice 2026', 'ESL Pro League S21'],
                    created_date='2026-01-25'
                ),
                Team(
                    id='TM007',
                    name='Virtus.pro',
                    tag='VP',
                    country='Россия',
                    rating=2700,
                    players=['Jame', 'FL1T', 'n0rb3r7', 'fame', 'Qikert'],
                    wins=60,
                    losses=40,
                    tournaments=['IEM Sydney 2026', 'CCT Online'],
                    created_date='2026-02-01'
                ),
                Team(
                    id='TM008',
                    name='Cloud9',
                    tag='C9',
                    country='США',
                    rating=2650,
                    players=['sh1ro', 'Ax1Le', 'Hobbit', 'buster', 'nafany'],
                    wins=58,
                    losses=42,
                    tournaments=['BLAST Premier World Final', 'IEM Dallas'],
                    created_date='2026-02-05'
                )
            ]

            self.tournaments = [
                Tournament(
                    id='T001',
                    name='PGL Major Copenhagen 2026',
                    game='CS:GO 2',
                    format='Швейцарская система + Playoffs',
                    max_teams=24,
                    prize=1250000,
                    start_date='2026-05-15',
                    end_date='2026-05-30',
                    status=TournamentStatus.SCHEDULED,
                    teams=['Team Spirit', 'Team Vitality', 'NAVI', 'Team Falcons'],
                    description='Первый мейджор 2026 года в Копенгагене.',
                    matches=self.generate_sample_matches(['Team Spirit', 'Team Vitality', 'NAVI', 'Team Falcons']),
                    bracket={},
                    rules='Формат: Швейцарская система + Single Elimination Playoffs',
                    organizer='PGL'
                ),
                Tournament(
                    id='T002',
                    name='IEM Katowice 2026',
                    game='CS:GO 2',
                    format='Групповая + Playoffs',
                    max_teams=16,
                    prize=1000000,
                    start_date='2026-02-25',
                    end_date='2026-03-06',
                    status=TournamentStatus.ACTIVE,
                    teams=['Team Spirit', 'Team Vitality', 'Team Falcons', 'NAVI', 'FaZe Clan', 'G2 Esports'],
                    description='Легендарный турнир в Катовице.',
                    matches=self.generate_sample_matches(
                        ['Team Spirit', 'Team Vitality', 'Team Falcons', 'NAVI', 'FaZe Clan', 'G2 Esports']),
                    bracket={},
                    rules='Формат: Две группы по 8 команд + Playoffs',
                    organizer='ESL'
                ),
                Tournament(
                    id='T003',
                    name='BLAST Premier World Final 2026',
                    game='CS:GO 2',
                    format='Одн. выбывание',
                    max_teams=8,
                    prize=1000000,
                    start_date='2026-12-10',
                    end_date='2026-12-15',
                    status=TournamentStatus.REGISTRATION,
                    teams=[],
                    description='Финальный турнир серии BLAST Premier.',
                    matches=[],
                    bracket={},
                    rules='Формат: Single Elimination',
                    organizer='BLAST'
                )
            ]

            self.data_modified = True
        except Exception as e:
            messagebox.showerror("Ошибка загрузки тестовых данных",
                                 f"Не удалось загрузить тестовые данные: {str(e)}")

    def generate_sample_matches(self, teams):
        """Генерация тестовых матчей"""
        matches = []
        try:
            for i in range(0, len(teams), 2):
                if i + 1 < len(teams):
                    match = {
                        'id': f"M{len(matches) + 1:03d}",
                        'team1': teams[i],
                        'team2': teams[i + 1],
                        'round': 1,
                        'status': random.choice(['scheduled', 'finished', 'live']),
                        'winner': random.choice([teams[i], teams[i + 1]]) if i % 3 == 0 else None,
                        'score1': random.randint(0, 16),
                        'score2': random.randint(0, 16),
                        'date': datetime.datetime.now().strftime("%Y-%m-%d"),
                        'map': random.choice(['Mirage', 'Inferno', 'Nuke', 'Ancient']),
                        'stream_url': 'https://twitch.tv/cyberarena'
                    }
                    matches.append(match)
        except Exception as e:
            print(f"Ошибка генерации матчей: {e}")
        return matches

    def setup_widget_styles(self):
        """Настройка стилей для виджетов Tkinter"""
        try:
            style = ttk.Style()
            style.theme_use('default')

            style.configure('TFrame', background=self.colors['bg_dark'])
            style.configure('Custom.TFrame', background=self.colors['card_bg'])
            style.configure('TLabel', background=self.colors['bg_dark'],
                            foreground=self.colors['text_primary'])
            style.configure('TButton', background=self.colors['button_default'],
                            foreground=self.colors['button_text'],
                            bordercolor=self.colors['border'])
            style.configure('TNotebook', background=self.colors['bg_dark'],
                            tabbackground=self.colors['bg_medium'],
                            tabforeground=self.colors['text_primary'])
            style.configure('TNotebook.Tab', background=self.colors['bg_medium'],
                            foreground=self.colors['text_primary'], padding=[10, 5])
            style.configure('TSpinbox', background=self.colors['bg_light'],
                            foreground=self.colors['text_primary'],
                            fieldbackground=self.colors['bg_light'])
            style.configure('TCombobox', background=self.colors['bg_light'],
                            foreground=self.colors['text_primary'],
                            fieldbackground=self.colors['bg_light'])
        except Exception as e:
            print(f"Ошибка настройки стилей: {e}")

    # ========== NEW IMPROVED BRACKET SYSTEM ==========

    def draw_dynamic_bracket(self):
        """Динамическая отрисовка турнирной сетки"""
        try:
            for widget in self.bracket_frame.winfo_children():
                widget.destroy()

            if not self.current_tournament:
                tk.Label(self.bracket_frame, text="Выберите турнир для просмотра сетки",
                         font=('Arial', 16),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_secondary']).pack(expand=True)
                return

            teams = self.current_tournament.teams
            if not teams:
                tk.Label(self.bracket_frame, text="Нет команд в турнире. Добавьте команды для создания сетки.",
                         font=('Arial', 14),
                         bg=self.colors['card_bg'],
                         fg=self.colors['warning']).pack(expand=True)

                # Кнопка для добавления команд
                button_frame = tk.Frame(self.bracket_frame, bg=self.colors['card_bg'])
                button_frame.pack(pady=20)

                tk.Button(button_frame, text="➕ ИМПОРТИРОВАТЬ КОМАНДЫ",
                          command=self.import_teams_to_tournament,
                          bg=self.colors['primary'],
                          fg=self.colors['button_text'],
                          font=('Arial', 12, 'bold'),
                          bd=0,
                          padx=20,
                          pady=10,
                          cursor='hand2').pack()
                return

            format_type = self.bracket_format.get()

            if format_type == "Одн. выбывание":
                self.draw_single_elimination_bracket_improved(teams)
            elif format_type == "Дв. выбывание":
                self.draw_double_elimination_bracket_improved(teams)
            else:
                self.draw_round_robin_bracket_improved(teams)
        except Exception as e:
            messagebox.showerror("Ошибка отрисовки сетки",
                                 f"Произошла ошибка при отрисовке турнирной сетки: {str(e)}")

    def draw_single_elimination_bracket_improved(self, teams):
        """Улучшенная отрисовка сетки с одинарным выбыванием"""
        try:
            import math

            # Создаем контейнер с прокруткой
            canvas = tk.Canvas(self.bracket_frame, bg=self.colors['card_bg'], highlightthickness=0)
            scrollbar_y = ttk.Scrollbar(self.bracket_frame, orient="vertical", command=canvas.yview)
            scrollbar_x = ttk.Scrollbar(self.bracket_frame, orient="horizontal", command=canvas.xview)

            scrollable_frame = tk.Frame(canvas, bg=self.colors['card_bg'])

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

            scrollbar_y.pack(side="right", fill="y")
            scrollbar_x.pack(side="bottom", fill="x")
            canvas.pack(side="left", fill="both", expand=True)

            # Заголовок
            tk.Label(scrollable_frame, text=f"ТУРНИРНАЯ СЕТКА: {self.current_tournament.name}",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['primary']).pack(pady=20)

            # Информация о турнире
            info_frame = tk.Frame(scrollable_frame, bg=self.colors['bg_light'])
            info_frame.pack(fill='x', padx=20, pady=(0, 20), ipadx=10, ipady=5)

            tk.Label(info_frame,
                     text=f"Команд: {len(teams)} | Формат: {self.current_tournament.format} | Приз: ${self.current_tournament.prize:,}",
                     font=('Arial', 12),
                     bg=self.colors['bg_light'],
                     fg=self.colors['text_primary']).pack()

            # Рассчитываем количество раундов
            num_teams = len(teams)
            num_rounds = math.ceil(math.log2(num_teams))
            if num_rounds < 1:
                num_rounds = 1

            # Создаем раунды
            rounds_container = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
            rounds_container.pack(fill='both', expand=True, padx=20, pady=10)

            round_frames = []

            for round_idx in range(num_rounds):
                round_frame = tk.Frame(rounds_container, bg=self.colors['card_bg'])
                round_frame.pack(side='left', fill='y', expand=True, padx=10)
                round_frames.append(round_frame)

                # Название раунда
                round_names = ["1/{}".format(2 ** i) for i in range(num_rounds, 0, -1)]
                round_names[-1] = "ФИНАЛ"
                if num_rounds > 1:
                    round_names[-2] = "ПОЛУФИНАЛЫ"
                if num_rounds > 2:
                    round_names[-3] = "ЧЕТВЕРТЬФИНАЛЫ"

                tk.Label(round_frame, text=round_names[round_idx],
                         font=('Arial', 14, 'bold'),
                         bg=self.colors['primary'],
                         fg=self.colors['button_text'],
                         padx=15,
                         pady=5).pack(pady=(0, 15))

                # Создаем матчи для этого раунда
                num_matches = 2 ** (num_rounds - round_idx - 1)

                for match_idx in range(num_matches):
                    match_frame = tk.Frame(round_frame, bg=self.colors['match_bg'],
                                           relief='solid', bd=1,
                                           highlightbackground=self.colors['border'])
                    match_frame.pack(pady=12, fill='x')

                    # Вычисляем индексы команд
                    team1_idx = match_idx * 2
                    team2_idx = match_idx * 2 + 1

                    # Получаем имена команд
                    team1_name = teams[team1_idx] if team1_idx < len(teams) else "TBD"
                    team2_name = teams[team2_idx] if team2_idx < len(teams) else "TBD"

                    # Находим объекты команд для получения тегов и рейтингов
                    team1_obj = next((t for t in self.teams if t.name == team1_name), None)
                    team2_obj = next((t for t in self.teams if t.name == team2_name), None)

                    # Генерируем результаты
                    if team1_name != "TBD" and team2_name != "TBD":
                        score1 = random.randint(0, 16)
                        score2 = random.randint(0, 16)
                        winner = team1_name if score1 > score2 else team2_name
                    else:
                        score1 = 0
                        score2 = 0
                        winner = None

                    # Отображаем команду 1
                    team1_frame = tk.Frame(match_frame, bg=self.colors['match_bg'])
                    team1_frame.pack(fill='x', padx=10, pady=8)

                    team1_color = self.colors['match_winner'] if winner == team1_name else self.colors['text_primary']

                    # Сокращаем длинное имя
                    display_name1 = team1_name
                    if len(display_name1) > 15:
                        display_name1 = display_name1[:13] + "..."

                    # Отображаем название команды и тег
                    name_frame = tk.Frame(team1_frame, bg=self.colors['match_bg'])
                    name_frame.pack(side='left', fill='x', expand=True)

                    tk.Label(name_frame, text=display_name1,
                             font=('Arial', 11),
                             bg=self.colors['match_bg'],
                             fg=team1_color,
                             anchor='w').pack(side='left')

                    if team1_obj and team1_obj.tag:
                        tk.Label(name_frame, text=f" [{team1_obj.tag}]",
                                 font=('Arial', 10),
                                 bg=self.colors['match_bg'],
                                 fg=self.colors['primary']).pack(side='left', padx=(5, 10))

                    # Отображаем счет
                    tk.Label(team1_frame, text=f"{score1}",
                             font=('Arial', 12, 'bold'),
                             bg=self.colors['match_bg'],
                             fg=team1_color,
                             width=3).pack(side='right')

                    # Разделитель между командами
                    tk.Frame(match_frame, bg=self.colors['border'], height=1).pack(fill='x', padx=5)

                    # Отображаем команду 2
                    team2_frame = tk.Frame(match_frame, bg=self.colors['match_bg'])
                    team2_frame.pack(fill='x', padx=10, pady=8)

                    team2_color = self.colors['match_winner'] if winner == team2_name else self.colors['text_primary']

                    # Сокращаем длинное имя
                    display_name2 = team2_name
                    if len(display_name2) > 15:
                        display_name2 = display_name2[:13] + "..."

                    # Отображаем название команды и тег
                    name_frame2 = tk.Frame(team2_frame, bg=self.colors['match_bg'])
                    name_frame2.pack(side='left', fill='x', expand=True)

                    tk.Label(name_frame2, text=display_name2,
                             font=('Arial', 11),
                             bg=self.colors['match_bg'],
                             fg=team2_color,
                             anchor='w').pack(side='left')

                    if team2_obj and team2_obj.tag:
                        tk.Label(name_frame2, text=f" [{team2_obj.tag}]",
                                 font=('Arial', 10),
                                 bg=self.colors['match_bg'],
                                 fg=self.colors['primary']).pack(side='left', padx=(5, 10))

                    # Отображаем счет
                    tk.Label(team2_frame, text=f"{score2}",
                             font=('Arial', 12, 'bold'),
                             bg=self.colors['match_bg'],
                             fg=team2_color,
                             width=3).pack(side='right')

                    # Отображаем ID матча
                    tk.Label(match_frame, text=f"Матч {match_idx + 1}",
                             font=('Arial', 9),
                             bg=self.colors['match_bg'],
                             fg=self.colors['text_muted']).pack(pady=(0, 5))

                    # Если есть победитель, показываем его
                    if winner:
                        tk.Label(match_frame, text=f"🏆 {winner[:15]}",
                                 font=('Arial', 10, 'bold'),
                                 bg=self.colors['success'],
                                 fg='white',
                                 pady=2).pack(fill='x', pady=(0, 5))

            # Отображаем чемпиона
            if num_rounds > 0 and len(teams) >= 2:
                champion_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
                champion_frame.pack(fill='x', pady=30, padx=20)

                # Выбираем случайного чемпиона из команд
                champion = random.choice(teams)
                champion_obj = next((t for t in self.teams if t.name == champion), None)

                tk.Label(champion_frame, text="🏆 ЧЕМПИОН ТУРНИРА 🏆",
                         font=('Arial', 18, 'bold'),
                         bg=self.colors['card_bg'],
                         fg='#FFD700').pack()

                tk.Label(champion_frame, text=champion,
                         font=('Arial', 20, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary'],
                         pady=5).pack()

                if champion_obj:
                    tk.Label(champion_frame, text=f"[{champion_obj.tag}] | Рейтинг: {champion_obj.rating}",
                             font=('Arial', 14),
                             bg=self.colors['card_bg'],
                             fg=self.colors['text_secondary']).pack()
        except Exception as e:
            messagebox.showerror("Ошибка отрисовки сетки",
                                 f"Произошла ошибка при отрисовке сетки с одинарным выбыванием: {str(e)}")

    def draw_double_elimination_bracket_improved(self, teams):
        """Улучшенная отрисовка сетки с двойным выбыванием"""
        try:
            main_container = tk.Frame(self.bracket_frame, bg=self.colors['card_bg'])
            main_container.pack(fill='both', expand=True, padx=10, pady=10)

            tk.Label(main_container, text="СЕТКА С ДВОЙНЫМ ВЫБЫВАНИЕМ",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['primary']).pack(pady=(0, 20))

            # Создаем верхнюю и нижнюю сетки
            brackets_container = tk.Frame(main_container, bg=self.colors['card_bg'])
            brackets_container.pack(fill='both', expand=True)

            # Верхняя сетка (победителей)
            upper_frame = tk.LabelFrame(brackets_container, text=" ВЕРХНЯЯ СЕТКА ",
                                        font=('Arial', 14, 'bold'),
                                        bg=self.colors['card_bg'],
                                        fg=self.colors['success'],
                                        labelanchor='n')
            upper_frame.pack(fill='both', expand=True, pady=(0, 20))

            tk.Label(upper_frame, text="Команды-победители продолжают в верхней сетке",
                     font=('Arial', 11),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(pady=(10, 15))

            # Создаем матчи верхней сетки
            upper_teams = teams[:min(len(teams), 8)]  # Берем до 8 команд для верхней сетки

            for i in range(0, len(upper_teams), 2):
                match_frame = tk.Frame(upper_frame, bg=self.colors['match_bg'],
                                       relief='solid', bd=1,
                                       highlightbackground=self.colors['border'])
                match_frame.pack(fill='x', pady=8, padx=20)

                if i < len(upper_teams):
                    team1 = upper_teams[i]
                    team2 = upper_teams[i + 1] if i + 1 < len(upper_teams) else "TBD"

                    # Находим объекты команд
                    team1_obj = next((t for t in self.teams if t.name == team1), None)
                    team2_obj = next((t for t in self.teams if t.name == team2), None)

                    # Генерируем результаты
                    if team1 != "TBD" and team2 != "TBD":
                        score1 = random.randint(10, 16)
                        score2 = random.randint(0, 14)
                        winner = team1 if score1 > score2 else team2
                        loser = team2 if winner == team1 else team1
                    else:
                        score1 = 0
                        score2 = 0
                        winner = None
                        loser = None

                    # Отображаем матч
                    self.create_match_display(match_frame, team1, team2, score1, score2, winner,
                                              team1_obj, team2_obj, i // 2 + 1)

                    # Показываем куда идет победитель и проигравший
                    if winner and loser:
                        info_frame = tk.Frame(match_frame, bg=self.colors['match_bg'])
                        info_frame.pack(fill='x', padx=10, pady=(0, 5))

                        tk.Label(info_frame, text=f"→ Верхняя сетка: {winner[:12]}",
                                 font=('Arial', 8, 'bold'),
                                 bg=self.colors['match_bg'],
                                 fg=self.colors['success']).pack(side='left')

                        tk.Label(info_frame, text=f"→ Нижняя сетка: {loser[:12]}",
                                 font=('Arial', 8, 'bold'),
                                 bg=self.colors['match_bg'],
                                 fg=self.colors['danger']).pack(side='right')

            # Нижняя сетка (проигравших)
            lower_frame = tk.LabelFrame(brackets_container, text=" НИЖНЯЯ СЕТКА ",
                                        font=('Arial', 14, 'bold'),
                                        bg=self.colors['card_bg'],
                                        fg=self.colors['danger'],
                                        labelanchor='n')
            lower_frame.pack(fill='both', expand=True)

            tk.Label(lower_frame, text="Команды-проигравшие продолжают в нижней сетке",
                     font=('Arial', 11),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(pady=(10, 15))

            # Создаем матчи нижней сетки
            lower_teams = ["Проигравший 1", "Проигравший 2", "Проигравший 3", "Проигравший 4"]

            for i in range(0, len(lower_teams), 2):
                match_frame = tk.Frame(lower_frame, bg=self.colors['match_bg'],
                                       relief='solid', bd=1,
                                       highlightbackground=self.colors['border'])
                match_frame.pack(fill='x', pady=8, padx=20)

                if i < len(lower_teams):
                    team1 = lower_teams[i]
                    team2 = lower_teams[i + 1] if i + 1 < len(lower_teams) else "TBD"

                    # Отображаем ожидающий матч
                    team1_frame = tk.Frame(match_frame, bg=self.colors['match_bg'])
                    team1_frame.pack(fill='x', padx=15, pady=12)

                    tk.Label(team1_frame, text=team1,
                             font=('Arial', 11),
                             bg=self.colors['match_bg'],
                             fg=self.colors['text_secondary']).pack(side='left')

                    tk.Label(team1_frame, text="?",
                             font=('Arial', 11, 'bold'),
                             bg=self.colors['match_bg'],
                             fg=self.colors['warning'],
                             width=3).pack(side='right')

                    tk.Frame(match_frame, bg=self.colors['border'], height=1).pack(fill='x', padx=10)

                    team2_frame = tk.Frame(match_frame, bg=self.colors['match_bg'])
                    team2_frame.pack(fill='x', padx=15, pady=12)

                    tk.Label(team2_frame, text=team2,
                             font=('Arial', 11),
                             bg=self.colors['match_bg'],
                             fg=self.colors['text_secondary']).pack(side='left')

                    tk.Label(team2_frame, text="?",
                             font=('Arial', 11, 'bold'),
                             bg=self.colors['match_bg'],
                             fg=self.colors['warning'],
                             width=3).pack(side='right')

                    tk.Label(match_frame, text="ОЖИДАЕТ СОПЕРНИКА",
                             font=('Arial', 9, 'bold'),
                             bg=self.colors['warning'],
                             fg='black',
                             pady=2).pack(fill='x', pady=(0, 5))
        except Exception as e:
            messagebox.showerror("Ошибка отрисовки сетки",
                                 f"Произошла ошибка при отрисовке сетки с двойным выбыванием: {str(e)}")

    def draw_round_robin_bracket_improved(self, teams):
        """Улучшенная отрисовка круговой системы"""
        try:
            main_container = tk.Frame(self.bracket_frame, bg=self.colors['card_bg'])
            main_container.pack(fill='both', expand=True, padx=10, pady=10)

            tk.Label(main_container, text="КРУГОВАЯ СИСТЕМА",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['primary']).pack(pady=(0, 20))

            # Создаем группы
            group_size = 4
            groups = [teams[i:i + group_size] for i in range(0, len(teams), group_size)]

            for group_idx, group_teams in enumerate(groups):
                group_frame = tk.LabelFrame(main_container, text=f" ГРУППА {group_idx + 1} ",
                                            font=('Arial', 14, 'bold'),
                                            bg=self.colors['card_bg'],
                                            fg=self.colors['info'],
                                            labelanchor='n')
                group_frame.pack(fill='x', pady=15, padx=20)

                # Таблица группы
                columns = ('#', 'Команда', 'И', 'В', 'П', 'Очки')

                style = ttk.Style()
                style.configure("Group.Treeview",
                                background=self.colors['bg_light'],
                                foreground=self.colors['text_primary'],
                                fieldbackground=self.colors['bg_light'],
                                font=('Arial', 10),
                                rowheight=30)

                style.configure("Group.Treeview.Heading",
                                background=self.colors['neutral_dark'],
                                foreground=self.colors['text_primary'],
                                font=('Arial', 11, 'bold'),
                                relief='flat')

                tree = ttk.Treeview(group_frame, columns=columns, show='headings',
                                    height=len(group_teams) + 1, style="Group.Treeview")

                col_widths = [40, 180, 40, 40, 40, 60]
                for col, width in zip(columns, col_widths):
                    tree.heading(col, text=col)
                    tree.column(col, width=width, anchor='center')

                # Генерируем данные для таблицы
                table_data = []
                for i, team_name in enumerate(group_teams):
                    team_obj = next((t for t in self.teams if t.name == team_name), None)
                    matches = random.randint(3, 6)
                    wins = random.randint(0, matches)
                    losses = matches - wins
                    points = wins * 3

                    table_data.append({
                        'team': team_name,
                        'tag': team_obj.tag if team_obj else '',
                        'matches': matches,
                        'wins': wins,
                        'losses': losses,
                        'points': points
                    })

                # Сортируем по очкам
                table_data.sort(key=lambda x: x['points'], reverse=True)

                # Добавляем данные в таблицу
                for i, data in enumerate(table_data):
                    display_name = data['team']
                    if len(display_name) > 18:
                        display_name = display_name[:16] + "..."

                    if data['tag']:
                        display_name += f" [{data['tag']}]"

                    tag = ''
                    if i < 2:
                        tag = 'top'
                    elif i >= len(table_data) - 1:
                        tag = 'bottom'

                    tree.insert('', 'end', tags=(tag,), values=(
                        i + 1,
                        display_name,
                        data['matches'],
                        data['wins'],
                        data['losses'],
                        data['points']
                    ))

                tree.tag_configure('top', background='#1a3c1a')
                tree.tag_configure('bottom', background='#3c1a1a')

                tree.pack(fill='x', padx=10, pady=10)

                # Показываем матчи группы
                tk.Label(group_frame, text="Матчи группы:",
                         font=('Arial', 12, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary']).pack(anchor='w', padx=10, pady=(15, 5))

                matches_frame = tk.Frame(group_frame, bg=self.colors['card_bg'])
                matches_frame.pack(fill='x', padx=10, pady=(0, 10))

                # Генерируем матчи между командами группы
                match_count = 0
                for i in range(len(group_teams)):
                    for j in range(i + 1, len(group_teams)):
                        if match_count < 3:  # Показываем только первые 3 матча
                            match_frame = tk.Frame(matches_frame, bg=self.colors['match_bg'])
                            match_frame.pack(fill='x', pady=3)

                            team1 = group_teams[i]
                            team2 = group_teams[j]

                            score1 = random.randint(0, 16)
                            score2 = random.randint(0, 16)

                            tk.Label(match_frame,
                                     text=f"{team1[:10]}{'...' if len(team1) > 10 else ''} {score1}-{score2} {team2[:10]}{'...' if len(team2) > 10 else ''}",
                                     font=('Arial', 10),
                                     bg=self.colors['match_bg'],
                                     fg=self.colors['text_primary'],
                                     pady=3).pack()

                            match_count += 1
        except Exception as e:
            messagebox.showerror("Ошибка отрисовки сетки",
                                 f"Произошла ошибка при отрисовке круговой системы: {str(e)}")

    def create_match_display(self, parent, team1_name, team2_name, score1, score2, winner,
                             team1_obj=None, team2_obj=None, match_num=1):
        """Создает отображение матча"""
        try:
            # Команда 1
            team1_frame = tk.Frame(parent, bg=self.colors['match_bg'])
            team1_frame.pack(fill='x', padx=10, pady=8)

            team1_color = self.colors['match_winner'] if winner == team1_name else self.colors['text_primary']

            # Сокращаем имя если нужно
            display_name1 = team1_name
            if len(display_name1) > 12:
                display_name1 = display_name1[:10] + "..."

            # Отображаем название и тег
            name_frame = tk.Frame(team1_frame, bg=self.colors['match_bg'])
            name_frame.pack(side='left', fill='x', expand=True)

            tk.Label(name_frame, text=display_name1,
                     font=('Arial', 11),
                     bg=self.colors['match_bg'],
                     fg=team1_color,
                     anchor='w').pack(side='left')

            if team1_obj and team1_obj.tag:
                tk.Label(name_frame, text=f" [{team1_obj.tag}]",
                         font=('Arial', 10),
                         bg=self.colors['match_bg'],
                         fg=self.colors['primary']).pack(side='left', padx=(5, 10))

            # Отображаем счет
            tk.Label(team1_frame, text=f"{score1}",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['match_bg'],
                     fg=team1_color,
                     width=3).pack(side='right')

            # Разделитель
            tk.Frame(parent, bg=self.colors['border'], height=1).pack(fill='x', padx=5)

            # Команда 2
            team2_frame = tk.Frame(parent, bg=self.colors['match_bg'])
            team2_frame.pack(fill='x', padx=10, pady=8)

            team2_color = self.colors['match_winner'] if winner == team2_name else self.colors['text_primary']

            # Сокращаем имя если нужно
            display_name2 = team2_name
            if len(display_name2) > 12:
                display_name2 = display_name2[:10] + "..."

            # Отображаем название и тег
            name_frame2 = tk.Frame(team2_frame, bg=self.colors['match_bg'])
            name_frame2.pack(side='left', fill='x', expand=True)

            tk.Label(name_frame2, text=display_name2,
                     font=('Arial', 11),
                     bg=self.colors['match_bg'],
                     fg=team2_color,
                     anchor='w').pack(side='left')

            if team2_obj and team2_obj.tag:
                tk.Label(name_frame2, text=f" [{team2_obj.tag}]",
                         font=('Arial', 10),
                         bg=self.colors['match_bg'],
                         fg=self.colors['primary']).pack(side='left', padx=(5, 10))

            # Отображаем счет
            tk.Label(team2_frame, text=f"{score2}",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['match_bg'],
                     fg=team2_color,
                     width=3).pack(side='right')

            # ID матча
            tk.Label(parent, text=f"Матч {match_num}",
                     font=('Arial', 9),
                     bg=self.colors['match_bg'],
                     fg=self.colors['text_muted']).pack(pady=(0, 5))
        except Exception as e:
            print(f"Ошибка создания отображения матча: {e}")

    # ========== TEAM IMPORT SYSTEM ==========

    def import_teams_to_tournament(self):
        """Импорт команд в текущий турнир"""
        try:
            if not self.current_tournament:
                messagebox.showwarning("Внимание", "Сначала выберите турнир!")
                return

            # Проверяем, не заполнен ли уже турнир
            if len(self.current_tournament.teams) >= self.current_tournament.max_teams:
                messagebox.showwarning("Ошибка",
                                       f"Турнир уже заполнен! Максимум команд: {self.current_tournament.max_teams}")
                return

            dialog = tk.Toplevel(self.root)
            dialog.title("Импорт команд в турнир")
            dialog.geometry("800x600")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            # Заголовок
            tk.Label(dialog, text=f"Импорт команд в турнир: {self.current_tournament.name}",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=20)

            # Информация о турнире
            info_frame = tk.Frame(dialog, bg=self.colors['card_bg'])
            info_frame.pack(fill='x', padx=30, pady=10, ipady=10)

            tk.Label(info_frame,
                     text=f"Доступно мест: {self.current_tournament.max_teams - len(self.current_tournament.teams)} из {self.current_tournament.max_teams}",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['warning']).pack()

            # Способы импорта
            tk.Label(dialog, text="Выберите способ добавления команд:",
                     font=('Arial', 14, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=(20, 10))

            button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            button_frame.pack(fill='x', padx=50, pady=20)

            # Кнопки импорта
            tk.Button(button_frame, text="📁 ИМПОРТ ИЗ ФАЙЛА",
                      command=lambda: self.import_teams_from_file(dialog),
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2').pack(fill='x', pady=10)

            tk.Button(button_frame, text="👥 ВЫБРАТЬ ИЗ СУЩЕСТВУЮЩИХ",
                      command=lambda: self.select_existing_teams(dialog),
                      bg=self.colors['info'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2').pack(fill='x', pady=10)

            tk.Button(button_frame, text="➕ СОЗДАТЬ НОВЫЕ КОМАНДЫ",
                      command=lambda: self.create_new_teams_for_tournament(dialog),
                      bg=self.colors['success'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2').pack(fill='x', pady=10)

            # Кнопка отмены
            tk.Button(dialog, text="ОТМЕНА",
                      command=dialog.destroy,
                      bg=self.colors['bg_medium'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 12),
                      bd=0,
                      padx=30,
                      pady=10,
                      cursor='hand2').pack(pady=20)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога импорта: {str(e)}")

    def import_teams_from_file(self, parent_dialog=None):
        """Импорт команд из файла"""
        try:
            file_path = filedialog.askopenfilename(
                title="Выберите файл с командами",
                filetypes=[
                    ("JSON файлы", "*.json"),
                    ("CSV файлы", "*.csv"),
                    ("Текстовые файлы", "*.txt"),
                    ("Все файлы", "*.*")
                ]
            )

            if not file_path:
                return

            try:
                imported_teams = []

                if file_path.endswith('.json'):
                    imported_teams = self.import_teams_from_json(file_path)
                elif file_path.endswith('.csv'):
                    imported_teams = self.import_teams_from_csv(file_path)
                elif file_path.endswith('.txt'):
                    imported_teams = self.import_teams_from_text(file_path)
                else:
                    messagebox.showwarning("Внимание", "Неподдерживаемый формат файла")
                    return

                if imported_teams:
                    self.show_team_selection_dialog(imported_teams, "Выберите команды для добавления в турнир")
                else:
                    messagebox.showwarning("Внимание", "Не удалось импортировать команды из файла")

                if parent_dialog:
                    parent_dialog.destroy()

            except Exception as e:
                messagebox.showerror("Ошибка импорта", f"Не удалось импортировать команды: {str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при выборе файла: {str(e)}")

    def import_teams_from_json(self, file_path):
        """Импорт команд из JSON файла"""
        imported_teams = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Проверяем различные форматы JSON
            if isinstance(data, list):
                # Формат: список команд
                for team_data in data:
                    try:
                        team = Team(
                            id=f"IMP_{len(self.teams) + len(imported_teams) + 1:03d}",
                            name=team_data.get('name', f"Команда {len(imported_teams) + 1}"),
                            tag=team_data.get('tag', f"T{len(imported_teams) + 1}"),
                            country=team_data.get('country', 'Не указана'),
                            rating=int(team_data.get('rating', random.randint(1500, 2500))),
                            players=team_data.get('players', ['Игрок 1', 'Игрок 2', 'Игрок 3', 'Игрок 4', 'Игрок 5']),
                            wins=int(team_data.get('wins', 0)),
                            losses=int(team_data.get('losses', 0)),
                            tournaments=[],
                            created_date=datetime.datetime.now().strftime("%Y-%m-%d")
                        )
                        # Валидация импортированных данных
                        is_valid, _, _ = Validator.validate_length(team.name, 1, 50, "Название команды")
                        if is_valid:
                            imported_teams.append(team)
                    except Exception as e:
                        print(f"Ошибка обработки команды: {e}")

            elif isinstance(data, dict) and 'teams' in data:
                # Формат: {'teams': [...]}
                for team_data in data['teams']:
                    try:
                        team = Team(
                            id=f"IMP_{len(self.teams) + len(imported_teams) + 1:03d}",
                            name=team_data.get('name', f"Команда {len(imported_teams) + 1}"),
                            tag=team_data.get('tag', f"T{len(imported_teams) + 1}"),
                            country=team_data.get('country', 'Не указана'),
                            rating=int(team_data.get('rating', random.randint(1500, 2500))),
                            players=team_data.get('players', ['Игрок 1', 'Игрок 2', 'Игрок 3', 'Игрок 4', 'Игрок 5']),
                            wins=int(team_data.get('wins', 0)),
                            losses=int(team_data.get('losses', 0)),
                            tournaments=[],
                            created_date=datetime.datetime.now().strftime("%Y-%m-%d")
                        )
                        # Валидация импортированных данных
                        is_valid, _, _ = Validator.validate_length(team.name, 1, 50, "Название команды")
                        if is_valid:
                            imported_teams.append(team)
                    except Exception as e:
                        print(f"Ошибка обработки команды: {e}")
        except Exception as e:
            raise Exception(f"Ошибка чтения JSON файла: {str(e)}")

        return imported_teams

    def import_teams_from_csv(self, file_path):
        """Импорт команд из CSV файла"""
        imported_teams = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                for row in reader:
                    try:
                        # Парсим игроков
                        players_str = row.get('players', '') or row.get('Players', '') or row.get('Игроки', '')
                        if players_str:
                            players = [p.strip() for p in players_str.split(';') if p.strip()]
                        else:
                            players = ['Игрок 1', 'Игрок 2', 'Игрок 3', 'Игрок 4', 'Игрок 5']

                        # Получаем и валидируем название
                        name = (row.get('name') or row.get('Name') or
                                row.get('Название') or f"Команда {len(imported_teams) + 1}")
                        is_valid, name, _ = Validator.validate_length(name, 1, 50, "Название команды")
                        if not is_valid:
                            continue

                        team = Team(
                            id=f"IMP_{len(self.teams) + len(imported_teams) + 1:03d}",
                            name=name,
                            tag=row.get('tag') or row.get('Tag') or row.get('Тег') or f"T{len(imported_teams) + 1}",
                            country=row.get('country') or row.get('Country') or row.get('Страна') or 'Не указана',
                            rating=int(
                                row.get('rating') or row.get('Rating') or row.get('Рейтинг') or random.randint(1500,
                                                                                                               2500)),
                            players=players,
                            wins=int(row.get('wins') or row.get('Wins') or row.get('Победы') or 0),
                            losses=int(row.get('losses') or row.get('Losses') or row.get('Поражения') or 0),
                            tournaments=[],
                            created_date=datetime.datetime.now().strftime("%Y-%m-%d")
                        )
                        imported_teams.append(team)
                    except Exception as e:
                        print(f"Ошибка обработки строки CSV: {e}")
        except Exception as e:
            raise Exception(f"Ошибка чтения CSV файла: {str(e)}")

        return imported_teams

    def import_teams_from_text(self, file_path):
        """Импорт команд из текстового файла"""
        imported_teams = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # Предполагаем формат: Название команды | Тег | Страна
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                try:
                    parts = line.split('|')
                    if len(parts) >= 1:
                        name = parts[0].strip()
                        # Валидация названия
                        is_valid, name, _ = Validator.validate_length(name, 1, 50, "Название команды")
                        if not is_valid:
                            continue

                        team = Team(
                            id=f"IMP_{len(self.teams) + len(imported_teams) + 1:03d}",
                            name=name,
                            tag=parts[1].strip() if len(parts) > 1 else f"T{len(imported_teams) + 1}",
                            country=parts[2].strip() if len(parts) > 2 else 'Не указана',
                            rating=random.randint(1500, 2500),
                            players=[f"Игрок {i + 1}" for i in range(5)],
                            wins=0,
                            losses=0,
                            tournaments=[],
                            created_date=datetime.datetime.now().strftime("%Y-%m-%d")
                        )
                        imported_teams.append(team)
                except Exception as e:
                    print(f"Ошибка обработки строки: {e}")
        except Exception as e:
            raise Exception(f"Ошибка чтения текстового файла: {str(e)}")

        return imported_teams

    def select_existing_teams(self, parent_dialog):
        """Выбор существующих команд для добавления в турнир"""
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Выбор команд из базы данных")
            dialog.geometry("900x700")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            # Заголовок
            tk.Label(dialog, text="Выберите команды для добавления в турнир",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=20)

            # Информация о доступных местах
            available_slots = self.current_tournament.max_teams - len(self.current_tournament.teams)
            info_frame = tk.Frame(dialog, bg=self.colors['card_bg'])
            info_frame.pack(fill='x', padx=30, pady=10, ipady=10)

            tk.Label(info_frame,
                     text=f"Доступно мест: {available_slots} | Выберите до {available_slots} команд",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['warning']).pack()

            # Список команд с чекбоксами
            list_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            list_frame.pack(fill='both', expand=True, padx=30, pady=10)

            # Получаем команды, которые еще не в турнире
            existing_team_names = set(self.current_tournament.teams)
            available_teams = [team for team in self.teams if team.name not in existing_team_names]

            if not available_teams:
                tk.Label(list_frame, text="Нет доступных команд для добавления",
                         font=('Arial', 14),
                         bg=self.colors['bg_dark'],
                         fg=self.colors['text_secondary']).pack(expand=True)
            else:
                # Создаем canvas для прокрутки
                canvas = tk.Canvas(list_frame, bg=self.colors['bg_dark'], highlightthickness=0)
                scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
                scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

                scrollable_frame.bind(
                    "<Configure>",
                    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
                )

                canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
                canvas.configure(yscrollcommand=scrollbar.set)

                scrollbar.pack(side="right", fill="y")
                canvas.pack(side="left", fill="both", expand=True)

                # Переменные для чекбоксов
                self.selected_existing_teams = []
                check_vars = {}

                for team in available_teams:
                    team_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
                    team_frame.pack(fill='x', pady=5, padx=5)

                    var = tk.BooleanVar(value=False)
                    check_vars[team.name] = var

                    tk.Checkbutton(team_frame, variable=var,
                                   bg=self.colors['card_bg'],
                                   activebackground=self.colors['card_bg'],
                                   selectcolor=self.colors['primary']).pack(side='left', padx=10)

                    tk.Label(team_frame, text=team.name,
                             font=('Arial', 12, 'bold'),
                             bg=self.colors['card_bg'],
                             fg=self.colors['text_primary'],
                             width=25,
                             anchor='w').pack(side='left', padx=10)

                    tk.Label(team_frame, text=f"[{team.tag}]",
                             font=('Arial', 11),
                             bg=self.colors['card_bg'],
                             fg=self.colors['primary']).pack(side='left', padx=10)

                    tk.Label(team_frame, text=team.country,
                             font=('Arial', 11),
                             bg=self.colors['card_bg'],
                             fg=self.colors['text_secondary']).pack(side='left', padx=10)

                    tk.Label(team_frame, text=f"Рейтинг: {team.rating}",
                             font=('Arial', 11),
                             bg=self.colors['card_bg'],
                             fg=self.colors['warning']).pack(side='left', padx=10)

                # Кнопки
                button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
                button_frame.pack(fill='x', pady=20, padx=30)

                def add_selected_teams():
                    try:
                        selected_teams = []
                        for team_name, var in check_vars.items():
                            if var.get():
                                team = next((t for t in available_teams if t.name == team_name), None)
                                if team:
                                    selected_teams.append(team)

                        if not selected_teams:
                            messagebox.showwarning("Внимание", "Выберите хотя бы одну команду!")
                            return

                        if len(selected_teams) > available_slots:
                            messagebox.showwarning("Ошибка",
                                                   f"Вы выбрали {len(selected_teams)} команд, но доступно только {available_slots} мест!")
                            return

                        self.add_teams_to_current_tournament(selected_teams)
                        dialog.destroy()
                        if parent_dialog:
                            parent_dialog.destroy()
                    except Exception as e:
                        messagebox.showerror("Ошибка", f"Произошла ошибка при добавлении команд: {str(e)}")

                tk.Button(button_frame, text="ДОБАВИТЬ ВЫБРАННЫЕ",
                          command=add_selected_teams,
                          bg=self.colors['primary'],
                          fg=self.colors['button_text'],
                          font=('Arial', 12, 'bold'),
                          bd=0,
                          padx=30,
                          pady=10,
                          cursor='hand2').pack(side='left', padx=10)

                tk.Button(button_frame, text="ОТМЕНА",
                          command=dialog.destroy,
                          bg=self.colors['bg_medium'],
                          fg=self.colors['text_primary'],
                          font=('Arial', 12),
                          bd=0,
                          padx=30,
                          pady=10,
                          cursor='hand2').pack(side='left', padx=10)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога выбора команд: {str(e)}")

    def create_new_teams_for_tournament(self, parent_dialog):
        """Создание новых команд для турнира"""
        try:
            available_slots = self.current_tournament.max_teams - len(self.current_tournament.teams)

            dialog = tk.Toplevel(self.root)
            dialog.title("Создание новых команд")
            dialog.geometry("700x600")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(dialog, text=f"Создание команд для турнира (доступно мест: {available_slots})",
                     font=('Arial', 16, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=20)

            # Форма для создания команд
            form_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            form_frame.pack(fill='both', expand=True, padx=30)

            # Количество команд
            count_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            count_frame.pack(fill='x', pady=10)

            tk.Label(count_frame, text="Количество команд для создания:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            self.team_count_var = tk.IntVar(value=min(4, available_slots))
            team_count_spin = tk.Spinbox(count_frame, from_=1, to=available_slots,
                                         textvariable=self.team_count_var,
                                         font=('Arial', 12),
                                         width=10,
                                         bg=self.colors['bg_light'],
                                         fg=self.colors['text_primary'],
                                         bd=0)
            team_count_spin.pack(anchor='w', pady=(5, 10))

            # Префикс для названий команд
            prefix_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            prefix_frame.pack(fill='x', pady=10)

            tk.Label(prefix_frame, text="Префикс для названий команд:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            self.prefix_entry = ValidatedEntry(prefix_frame, "", "text", required=True,
                                               min_val=1, max_val=20, field_name="Префикс")
            self.prefix_entry.set("Team")
            self.prefix_entry.pack(fill='x', pady=(5, 10))

            # Страна по умолчанию
            country_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            country_frame.pack(fill='x', pady=10)

            tk.Label(country_frame, text="Страна по умолчанию:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            self.country_entry = ValidatedEntry(country_frame, "", "country", required=False,
                                                min_val=2, max_val=50)
            self.country_entry.set("Россия")
            self.country_entry.pack(fill='x', pady=(5, 10))

            # Диапазон рейтинга
            rating_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            rating_frame.pack(fill='x', pady=10)

            tk.Label(rating_frame, text="Диапазон рейтинга команд:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            rating_range_frame = tk.Frame(rating_frame, bg=self.colors['bg_dark'])
            rating_range_frame.pack(anchor='w', pady=(5, 10))

            tk.Label(rating_range_frame, text="от",
                     font=('Arial', 11),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(0, 5))

            self.min_rating_var = tk.IntVar(value=1500)
            min_rating_spin = tk.Spinbox(rating_range_frame, from_=1000, to=3000,
                                         textvariable=self.min_rating_var,
                                         font=('Arial', 11),
                                         width=8,
                                         bg=self.colors['bg_light'],
                                         fg=self.colors['text_primary'],
                                         bd=0)
            min_rating_spin.pack(side='left', padx=5)

            tk.Label(rating_range_frame, text="до",
                     font=('Arial', 11),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=5)

            self.max_rating_var = tk.IntVar(value=2500)
            max_rating_spin = tk.Spinbox(rating_range_frame, from_=1000, to=3000,
                                         textvariable=self.max_rating_var,
                                         font=('Arial', 11),
                                         width=8,
                                         bg=self.colors['bg_light'],
                                         fg=self.colors['text_primary'],
                                         bd=0)
            max_rating_spin.pack(side='left', padx=5)

            # Кнопки
            button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            button_frame.pack(fill='x', pady=20, padx=30)

            def create_and_add_teams():
                try:
                    count = self.team_count_var.get()
                    prefix = self.prefix_entry.get().strip()
                    country = self.country_entry.get().strip()
                    min_rating = self.min_rating_var.get()
                    max_rating = self.max_rating_var.get()

                    # Валидация
                    if not self.prefix_entry.is_valid_field():
                        messagebox.showwarning("Ошибка", "Проверьте правильность заполнения полей")
                        return

                    if not prefix:
                        prefix = "Team"

                    if not country:
                        country = "Россия"

                    if min_rating > max_rating:
                        messagebox.showwarning("Ошибка",
                                               "Минимальный рейтинг не может быть больше максимального")
                        return

                    if count > available_slots:
                        messagebox.showwarning("Ошибка",
                                               f"Вы пытаетесь создать {count} команд, но доступно только {available_slots} мест!")
                        return

                    # Создаем команды
                    new_teams = []
                    for i in range(count):
                        team_name = f"{prefix} {i + 1}"
                        team_tag = f"{prefix[:3].upper()}{i + 1}"

                        team = Team(
                            id=f"NEW_{len(self.teams) + len(new_teams) + 1:03d}",
                            name=team_name,
                            tag=team_tag,
                            country=country,
                            rating=random.randint(min_rating, max_rating),
                            players=[f"Игрок {j + 1}" for j in range(5)],
                            wins=0,
                            losses=0,
                            tournaments=[],
                            created_date=datetime.datetime.now().strftime("%Y-%m-%d")
                        )
                        new_teams.append(team)

                    # Добавляем команды в базу и в турнир
                    for team in new_teams:
                        self.teams.append(team)

                    self.add_teams_to_current_tournament(new_teams)
                    dialog.destroy()
                    if parent_dialog:
                        parent_dialog.destroy()

                except Exception as e:
                    messagebox.showerror("Ошибка", f"Произошла ошибка при создании команд: {str(e)}")

            tk.Button(button_frame, text="СОЗДАТЬ И ДОБАВИТЬ",
                      command=create_and_add_teams,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=30,
                      pady=10,
                      cursor='hand2').pack(side='left', padx=10)

            tk.Button(button_frame, text="ОТМЕНА",
                      command=dialog.destroy,
                      bg=self.colors['bg_medium'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 12),
                      bd=0,
                      padx=30,
                      pady=10,
                      cursor='hand2').pack(side='left', padx=10)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога создания команд: {str(e)}")

    def show_team_selection_dialog(self, teams, title="Выбор команд"):
        """Показывает диалог выбора команд"""
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title(title)
            dialog.geometry("800x600")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(dialog, text=title,
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=20)

            # Проверяем доступные места
            available_slots = self.current_tournament.max_teams - len(self.current_tournament.teams)

            info_frame = tk.Frame(dialog, bg=self.colors['card_bg'])
            info_frame.pack(fill='x', padx=30, pady=10, ipady=10)

            tk.Label(info_frame,
                     text=f"Доступно мест: {available_slots} | Выберите до {available_slots} команд",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['warning']).pack()

            # Список команд
            list_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            list_frame.pack(fill='both', expand=True, padx=30, pady=10)

            # Создаем canvas для прокрутки
            canvas = tk.Canvas(list_frame, bg=self.colors['bg_dark'], highlightthickness=0)
            scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            scrollbar.pack(side="right", fill="y")
            canvas.pack(side="left", fill="both", expand=True)

            # Переменные для чекбоксов
            check_vars = {}

            for team in teams:
                team_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
                team_frame.pack(fill='x', pady=5, padx=5)

                var = tk.BooleanVar(value=False)
                check_vars[team.name] = var

                tk.Checkbutton(team_frame, variable=var,
                               bg=self.colors['card_bg'],
                               activebackground=self.colors['card_bg'],
                               selectcolor=self.colors['primary']).pack(side='left', padx=10)

                tk.Label(team_frame, text=team.name,
                         font=('Arial', 12, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary'],
                         width=25,
                         anchor='w').pack(side='left', padx=10)

                tk.Label(team_frame, text=f"[{team.tag}]",
                         font=('Arial', 11),
                         bg=self.colors['card_bg'],
                         fg=self.colors['primary']).pack(side='left', padx=10)

                tk.Label(team_frame, text=team.country,
                         font=('Arial', 11),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_secondary']).pack(side='left', padx=10)

                tk.Label(team_frame, text=f"Рейтинг: {team.rating}",
                         font=('Arial', 11),
                         bg=self.colors['card_bg'],
                         fg=self.colors['warning']).pack(side='left', padx=10)

            # Кнопки
            button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            button_frame.pack(fill='x', pady=20, padx=30)

            def add_selected_teams():
                try:
                    selected_teams = []
                    for team_name, var in check_vars.items():
                        if var.get():
                            team = next((t for t in teams if t.name == team_name), None)
                            if team:
                                selected_teams.append(team)

                    if not selected_teams:
                        messagebox.showwarning("Внимание", "Выберите хотя бы одну команду!")
                        return

                    if len(selected_teams) > available_slots:
                        messagebox.showwarning("Ошибка",
                                               f"Вы выбрали {len(selected_teams)} команд, но доступно только {available_slots} мест!")
                        return

                    # Добавляем выбранные команды
                    self.add_teams_to_current_tournament(selected_teams)
                    dialog.destroy()
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Произошла ошибка при добавлении команд: {str(e)}")

            def save_all_teams():
                """Сохранить все команды в базу"""
                try:
                    added_count = 0
                    for team in teams:
                        # Проверяем, нет ли уже такой команды
                        existing_team = next((t for t in self.teams if t.name == team.name), None)
                        if not existing_team:
                            self.teams.append(team)
                            added_count += 1
                    self.data_modified = True
                    messagebox.showinfo("Успех", f"{added_count} из {len(teams)} команд сохранены в базу данных!")
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Произошла ошибка при сохранении команд: {str(e)}")

            tk.Button(button_frame, text="ДОБАВИТЬ ВЫБРАННЫЕ В ТУРНИР",
                      command=add_selected_teams,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=20,
                      pady=10,
                      cursor='hand2').pack(side='left', padx=5)

            tk.Button(button_frame, text="СОХРАНИТЬ ВСЕ В БАЗУ",
                      command=save_all_teams,
                      bg=self.colors['info'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12),
                      bd=0,
                      padx=20,
                      pady=10,
                      cursor='hand2').pack(side='left', padx=5)

            tk.Button(button_frame, text="ОТМЕНА",
                      command=dialog.destroy,
                      bg=self.colors['bg_medium'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 12),
                      bd=0,
                      padx=20,
                      pady=10,
                      cursor='hand2').pack(side='left', padx=5)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога выбора команд: {str(e)}")

    def add_teams_to_current_tournament(self, teams):
        """Добавляет команды в текущий турнир"""
        try:
            if not self.current_tournament:
                messagebox.showwarning("Ошибка", "Не выбран турнир!")
                return

            added_count = 0
            for team in teams:
                # Проверяем, не добавлена ли уже команда
                if team.name not in self.current_tournament.teams:
                    # Проверяем, есть ли место в турнире
                    if len(self.current_tournament.teams) < self.current_tournament.max_teams:
                        self.current_tournament.teams.append(team.name)

                        # Добавляем турнир в историю команды
                        if self.current_tournament.name not in team.tournaments:
                            team.tournaments.append(self.current_tournament.name)
                        added_count += 1
                    else:
                        messagebox.showwarning("Ошибка",
                                               f"Турнир заполнен! Не удалось добавить команду: {team.name}")
                        break

            # Обновляем данные
            self.data_modified = True

            # Обновляем отображение сетки
            if hasattr(self, 'current_page') and self.current_page == self.nav_buttons[3]:  # Если мы на странице сеток
                self.draw_dynamic_bracket()

            if added_count > 0:
                messagebox.showinfo("Успех",
                                    f"Добавлено {added_count} команд в турнир '{self.current_tournament.name}'")
            else:
                messagebox.showinfo("Информация", "Новых команд не добавлено")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при добавлении команд: {str(e)}")

    # ========== AUTOMATION METHODS ==========

    def auto_generate_bracket(self):
        """Автоматическая генерация оптимальной сетки"""
        try:
            if not self.current_tournament:
                return None

            teams = self.current_tournament.teams
            if len(teams) < 2:
                return None

            bracket_type = self.bracket_format.get() if hasattr(self, 'bracket_format') else "Одн. выбывание"

            if bracket_type == "Одн. выбывание":
                return self.generate_single_elimination_bracket(teams)
            elif bracket_type == "Дв. выбывание":
                return self.generate_double_elimination_bracket(teams)
            else:
                return self.generate_round_robin_bracket(teams)
        except Exception as e:
            print(f"Ошибка генерации сетки: {e}")
            return None

    def generate_single_elimination_bracket(self, teams):
        """Генерация сетки с одинарным выбыванием"""
        try:
            import math
            num_rounds = math.ceil(math.log2(len(teams)))

            bracket = {
                'type': 'single_elimination',
                'rounds': [],
                'matches': []
            }

            sorted_teams = sorted(
                [team for team in teams if team in [t.name for t in self.teams]],
                key=lambda x: next((t.rating for t in self.teams if t.name == x), 0),
                reverse=True
            )

            for round_num in range(num_rounds):
                round_matches = []
                num_matches = 2 ** (num_rounds - round_num - 1)

                for match_num in range(num_matches):
                    team1_idx = match_num * 2
                    team2_idx = match_num * 2 + 1

                    match = {
                        'id': f"R{round_num + 1}_M{match_num + 1}",
                        'team1': sorted_teams[team1_idx] if team1_idx < len(sorted_teams) else "TBD",
                        'team2': sorted_teams[team2_idx] if team2_idx < len(sorted_teams) else "TBD",
                        'round': round_num + 1,
                        'winner_to': f"R{round_num + 2}_M{match_num // 2 + 1}" if round_num < num_rounds - 1 else "WINNER"
                    }
                    round_matches.append(match)

                bracket['rounds'].append({
                    'number': round_num + 1,
                    'name': self.get_round_name(round_num + 1, num_rounds),
                    'matches': round_matches
                })
                bracket['matches'].extend(round_matches)

            return bracket
        except Exception as e:
            print(f"Ошибка генерации сетки с одинарным выбыванием: {e}")
            return None

    def generate_double_elimination_bracket(self, teams):
        try:
            bracket = {
                'type': 'double_elimination',
                'upper_bracket': [],
                'lower_bracket': [],
                'grand_final': None
            }

            for i in range(0, len(teams), 2):
                if i + 1 < len(teams):
                    bracket['upper_bracket'].append({
                        'id': f"UB_M{i // 2 + 1}",
                        'team1': teams[i],
                        'team2': teams[i + 1],
                        'round': 1
                    })

            return bracket
        except Exception as e:
            print(f"Ошибка генерации сетки с двойным выбыванием: {e}")
            return None

    def generate_round_robin_bracket(self, teams):
        try:
            bracket = {
                'type': 'round_robin',
                'groups': [],
                'matches': []
            }

            group_size = 4
            groups = [teams[i:i + group_size] for i in range(0, len(teams), group_size)]

            for group_num, group_teams in enumerate(groups):
                group_matches = []
                for i in range(len(group_teams)):
                    for j in range(i + 1, len(group_teams)):
                        match = {
                            'id': f"G{group_num + 1}_M{len(group_matches) + 1}",
                            'team1': group_teams[i],
                            'team2': group_teams[j],
                            'group': group_num + 1
                        }
                        group_matches.append(match)

                bracket['groups'].append({
                    'number': group_num + 1,
                    'teams': group_teams,
                    'matches': group_matches
                })
                bracket['matches'].extend(group_matches)

            return bracket
        except Exception as e:
            print(f"Ошибка генерации круговой системы: {e}")
            return None

    def get_round_name(self, round_num, total_rounds):
        if round_num == total_rounds:
            return "ФИНАЛ"
        elif round_num == total_rounds - 1:
            return "1/2 ФИНАЛА"
        elif round_num == total_rounds - 2:
            return "1/4 ФИНАЛА"
        else:
            return f"1/{2 ** (total_rounds - round_num)} ФИНАЛА"

    def auto_schedule_matches(self):
        try:
            if not self.current_tournament:
                messagebox.showinfo("Внимание", "Выберите турнир для планирования матчей")
                return

            start_date = datetime.datetime.strptime(self.current_tournament.start_date, "%Y-%m-%d")

            for i, match in enumerate(self.current_tournament.matches):
                match_date = start_date + datetime.timedelta(days=i)
                match['scheduled_date'] = match_date.strftime("%Y-%m-%d")
                match['scheduled_time'] = f"{12 + i % 8}:00"

            self.data_modified = True
            messagebox.showinfo("Планирование", "Матчи успешно запланированы!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при планировании матчей: {str(e)}")

    def auto_update_ratings(self):
        try:
            updated_count = 0
            for team in self.teams:
                win_rate = team.wins / (team.wins + team.losses) if (team.wins + team.losses) > 0 else 0.5

                old_rating = team.rating
                if win_rate > 0.7:
                    team.rating += 50
                elif win_rate > 0.5:
                    team.rating += 25
                elif win_rate < 0.3:
                    team.rating -= 50
                elif win_rate < 0.5:
                    team.rating -= 25

                team.rating = max(1000, min(5000, team.rating))

                if team.rating != old_rating:
                    updated_count += 1

            self.data_modified = True
            self.show_dashboard()
            messagebox.showinfo("Рейтинги", f"Обновлены рейтинги {updated_count} команд!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при обновлении рейтингов: {str(e)}")

    def auto_check_registration(self):
        try:
            completed_tournaments = []
            for tournament in self.tournaments:
                if tournament.status == TournamentStatus.REGISTRATION:
                    if len(tournament.teams) >= tournament.max_teams:
                        tournament.status = TournamentStatus.SCHEDULED
                        completed_tournaments.append(tournament.name)
                        self.data_modified = True

            if completed_tournaments:
                messagebox.showinfo("Регистрация",
                                    f"Регистрация завершена для турниров:\n" + "\n".join(completed_tournaments))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при проверке регистрации: {str(e)}")

    # ========== DATA MANAGEMENT METHODS ==========

    def save_data(self):
        """Сохранение данных"""
        try:
            data = {
                'tournaments': self.tournaments,
                'teams': self.teams
            }
            if self.data_manager.save_data(data):
                self.data_modified = False
                return True
            return False
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные: {str(e)}")
            return False

    def save_data_backup(self):
        """Создание резервной копии данных"""
        try:
            backup_file = os.path.join(self.data_manager.backup_dir,
                                       self.data_manager.generate_backup_name())
            data = {
                'tournaments': self.tournaments,
                'teams': self.teams
            }
            if self.data_manager.save_data(data, backup_file):
                print(f"Резервная копия сохранена: {backup_file}")
        except Exception as e:
            print(f"Ошибка создания резервной копии: {e}")

    def export_data_enhanced(self):
        """Экспорт данных"""
        try:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[
                    ("CSV файлы", "*.csv"),
                    ("JSON файл", "*.json"),
                    ("Все файлы", "*.*")
                ]
            )

            if file_path:
                try:
                    if file_path.endswith('.csv'):
                        tournaments_file, teams_file = self.data_manager.export_to_csv(
                            {'tournaments': self.tournaments, 'teams': self.teams},
                            file_path
                        )
                        messagebox.showinfo("Экспорт",
                                            f"Данные экспортированы:\n{tournaments_file}\n{teams_file}")

                    elif file_path.endswith('.json'):
                        data = {
                            'tournaments': [t.to_dict() if hasattr(t, 'to_dict') else t
                                            for t in self.tournaments],
                            'teams': [t.to_dict() if hasattr(t, 'to_dict') else t
                                      for t in self.teams],
                            'export_date': datetime.datetime.now().isoformat(),
                            'exported_by': 'Cyber Arena'
                        }

                        with open(file_path, 'w', encoding='utf-8') as f:
                            json.dump(data, f, ensure_ascii=False, indent=2)

                        messagebox.showinfo("Экспорт", f"Данные экспортированы в {file_path}")

                except Exception as e:
                    messagebox.showerror("Ошибка", f"Ошибка экспорта: {str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при экспорте: {str(e)}")

    def import_data(self):
        """Импорт данных"""
        try:
            file_path = filedialog.askopenfilename(
                filetypes=[
                    ("JSON файлы", "*.json"),
                    ("CSV файлы", "*.csv"),
                    ("Все файлы", "*.*")
                ]
            )

            if file_path:
                try:
                    if file_path.endswith('.json'):
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)

                        imported_tournaments = []
                        for t in data.get('tournaments', []):
                            try:
                                tournament = Tournament(
                                    id=t['id'],
                                    name=t['name'],
                                    game=t['game'],
                                    format=t['format'],
                                    max_teams=t['max_teams'],
                                    prize=t['prize'],
                                    start_date=t['start_date'],
                                    end_date=t['end_date'],
                                    status=TournamentStatus(t.get('status', 'scheduled')),
                                    teams=t.get('teams', []),
                                    description=t.get('description', ''),
                                    matches=t.get('matches', []),
                                    bracket=t.get('bracket', {}),
                                    rules=t.get('rules', ''),
                                    organizer=t.get('organizer', 'Cyber Arena')
                                )
                                imported_tournaments.append(tournament)
                            except Exception as e:
                                print(f"Ошибка импорта турнира: {e}")

                        imported_teams = []
                        for tm in data.get('teams', []):
                            try:
                                team = Team(
                                    id=tm['id'],
                                    name=tm['name'],
                                    tag=tm['tag'],
                                    country=tm['country'],
                                    rating=tm['rating'],
                                    players=tm['players'],
                                    wins=tm['wins'],
                                    losses=tm['losses'],
                                    tournaments=tm.get('tournaments', []),
                                    created_date=tm.get('created_date', datetime.datetime.now().strftime("%Y-%m-%d"))
                                )
                                imported_teams.append(team)
                            except Exception as e:
                                print(f"Ошибка импорта команды: {e}")

                        self.tournaments.extend(imported_tournaments)
                        self.teams.extend(imported_teams)

                        self.data_modified = True
                        self.update_tournament_menu()

                        messagebox.showinfo("Импорт",
                                            f"Импортировано:\n"
                                            f"Турниров: {len(imported_tournaments)}\n"
                                            f"Команд: {len(imported_teams)}")
                    else:
                        messagebox.showwarning("Внимание", "Поддерживается только импорт JSON файлов")

                except Exception as e:
                    messagebox.showerror("Ошибка", f"Ошибка импорта: {str(e)}")

                self.show_dashboard()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при импорте: {str(e)}")

    def update_tournament_menu(self):
        """Обновление меню выбора турниров"""
        try:
            if hasattr(self, 'tournament_menu'):
                self.tournament_menu['values'] = [t.name for t in self.tournaments]
                if self.tournaments and not self.tournament_var.get():
                    self.tournament_var.set(self.tournaments[0].name)
                    self.current_tournament = self.tournaments[0]
        except Exception as e:
            print(f"Ошибка обновления меню турниров: {e}")

    # ========== UI SETUP ==========

    def setup_ui(self):
        """Настройка пользовательского интерфейса"""
        try:
            self.main_container = tk.Frame(self.root, bg=self.colors['bg_dark'])
            self.main_container.pack(fill='both', expand=True)

            self.setup_sidebar()
            self.setup_main_area()
            self.add_auto_actions_button()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при настройке интерфейса: {str(e)}")

    def setup_sidebar(self):
        """Настройка бокового меню"""
        try:
            self.sidebar = tk.Frame(self.main_container, bg=self.colors['sidebar_bg'], width=250)
            self.sidebar.pack(side='left', fill='y')
            self.sidebar.pack_propagate(False)

            logo_frame = tk.Frame(self.sidebar, bg=self.colors['sidebar_bg'])
            logo_frame.pack(fill='x', pady=(30, 40), padx=20)

            tk.Label(logo_frame, text="CYBER ARENA",
                     font=('Arial', 22, 'bold'),
                     bg=self.colors['sidebar_bg'],
                     fg=self.colors['primary']).pack()

            tk.Frame(self.sidebar,
                     bg=self.colors['border'],
                     height=1).pack(fill='x', padx=20, pady=(0, 20))

            nav_buttons = [
                ("📊 Дашборд", self.show_dashboard),
                ("🏆 Турниры", self.show_tournaments),
                ("👥 Команды", self.show_teams),
                ("📈 Брэкеты", self.show_brackets_improved),
                ("⚙️ Настройки", self.show_settings)
            ]

            self.nav_buttons = []
            for text, command in nav_buttons:
                btn = tk.Button(self.sidebar, text=text, command=command,
                                bg=self.colors['sidebar_bg'],
                                fg=self.colors['text_secondary'],
                                activebackground=self.colors['button_hover'],
                                activeforeground=self.colors['text_primary'],
                                font=('Arial', 13),
                                bd=0,
                                padx=20,
                                pady=15,
                                anchor='w',
                                cursor='hand2')
                btn.pack(fill='x', padx=10)
                self.nav_buttons.append(btn)

                btn.bind("<Enter>",
                         lambda e, b=btn: b.config(
                             bg=self.colors['bg_medium'],
                             fg=self.colors['text_primary']
                         ))
                btn.bind("<Leave>",
                         lambda e, b=btn: b.config(
                             bg=self.colors['sidebar_bg'],
                             fg=self.colors['text_secondary'] if b != self.current_page else self.colors['primary']
                         ))

            tk.Frame(self.sidebar,
                     bg=self.colors['border'],
                     height=1).pack(fill='x', padx=20, pady=(20, 10))

            bottom_frame = tk.Frame(self.sidebar, bg=self.colors['sidebar_bg'])
            bottom_frame.pack(side='bottom', fill='x', pady=20, padx=20)

            tk.Button(bottom_frame, text="+ СОЗДАТЬ ТУРНИР",
                      command=self.create_tournament_dialog_enhanced,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      height=2,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(fill='x', pady=(0, 10))

            user_frame = tk.Frame(bottom_frame, bg=self.colors['sidebar_bg'])
            user_frame.pack(fill='x', pady=10)

            tk.Label(user_frame, text="Администратор",
                     font=('Arial', 11, 'bold'),
                     bg=self.colors['sidebar_bg'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            tk.Label(user_frame, text="Cyber Arena",
                     font=('Arial', 10),
                     bg=self.colors['sidebar_bg'],
                     fg=self.colors['text_muted']).pack(anchor='w')
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при настройке бокового меню: {str(e)}")

    def add_auto_actions_button(self):
        """Добавление кнопки автоматизации"""
        try:
            auto_frame = tk.Frame(self.sidebar, bg=self.colors['sidebar_bg'])
            auto_frame.pack(side='bottom', fill='x', pady=10, padx=20)

            tk.Button(auto_frame, text="⚡ АВТОМАТИЗАЦИЯ",
                      command=self.show_auto_actions_menu,
                      bg=self.colors['accent_secondary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      height=2,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(fill='x')
        except Exception as e:
            print(f"Ошибка добавления кнопки автоматизации: {e}")

    def show_auto_actions_menu(self):
        """Показ меню автоматизации"""
        try:
            menu = tk.Menu(self.root, tearoff=0, bg=self.colors['card_bg'], fg=self.colors['text_primary'])

            menu.add_command(label="Обновить рейтинги команд", command=self.auto_update_ratings)
            menu.add_command(label="Проверить регистрацию", command=self.auto_check_registration)
            menu.add_command(label="Запланировать матчи", command=self.auto_schedule_matches)
            menu.add_separator()
            menu.add_command(label="Создать резервную копию", command=self.save_data_backup)
            menu.add_command(label="Импорт данных", command=self.import_data)
            menu.add_command(label="Экспорт данных", command=self.export_data_enhanced)

            try:
                menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
            finally:
                menu.grab_release()
        except Exception as e:
            print(f"Ошибка показа меню автоматизации: {e}")

    def setup_main_area(self):
        """Настройка основной области"""
        try:
            self.main_content = tk.Frame(self.main_container, bg=self.colors['bg_dark'])
            self.main_content.pack(side='left', fill='both', expand=True)

            self.setup_top_bar()

            self.content_frame = tk.Frame(self.main_content, bg=self.colors['bg_dark'])
            self.content_frame.pack(fill='both', expand=True, padx=20, pady=20)

            self.show_dashboard()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при настройке основной области: {str(e)}")

    def setup_top_bar(self):
        """Настройка верхней панели"""
        try:
            top_bar = tk.Frame(self.main_content, bg=self.colors['bg_medium'], height=70)
            top_bar.pack(fill='x', pady=(0, 1))
            top_bar.pack_propagate(False)

            self.title_label = tk.Label(top_bar, text="",
                                        font=('Arial', 20, 'bold'),
                                        bg=self.colors['bg_medium'],
                                        fg=self.colors['text_primary'])
            self.title_label.pack(side='left', padx=30, pady=20)

            action_frame = tk.Frame(top_bar, bg=self.colors['bg_medium'])
            action_frame.pack(side='right', padx=30, pady=15)

            self.tournament_var = tk.StringVar()
            self.tournament_menu = ttk.Combobox(action_frame,
                                                textvariable=self.tournament_var,
                                                values=[t.name for t in self.tournaments],
                                                state='readonly',
                                                width=30,
                                                font=('Arial', 11))

            style = ttk.Style()
            style.configure('Custom.TCombobox',
                            fieldbackground=self.colors['bg_light'],
                            background=self.colors['bg_light'],
                            foreground='#000000',
                            arrowcolor=self.colors['text_primary'])

            self.tournament_menu.configure(style='Custom.TCombobox')

            if self.tournaments:
                self.tournament_var.set(self.tournaments[0].name)
                self.current_tournament = self.tournaments[0]
            self.tournament_menu.pack(side='right', padx=(0, 20))
            self.tournament_menu.bind('<<ComboboxSelected>>', self.on_tournament_select)

            date_label = tk.Label(action_frame,
                                  text=datetime.datetime.now().strftime("%d.%m.%Y"),
                                  font=('Arial', 11),
                                  bg=self.colors['bg_medium'],
                                  fg=self.colors['text_secondary'])
            date_label.pack(side='right', padx=(20, 10))
        except Exception as e:
            print(f"Ошибка настройки верхней панели: {e}")

    def highlight_active_button(self, active_button):
        """Подсветка активной кнопки"""
        try:
            if self.current_page:
                self.current_page.config(
                    bg=self.colors['sidebar_bg'],
                    fg=self.colors['text_secondary']
                )

            for btn in self.nav_buttons:
                btn.config(
                    bg=self.colors['sidebar_bg'],
                    fg=self.colors['text_secondary']
                )

            if active_button in self.nav_buttons:
                active_button.config(
                    bg=self.colors['primary'],
                    fg=self.colors['button_text']
                )
                self.current_page = active_button
        except Exception as e:
            print(f"Ошибка подсветки кнопки: {e}")

    # ========== IMPROVED BRACKETS PAGE ==========

    def show_brackets_improved(self):
        """Улучшенная страница турнирных сеток"""
        try:
            self.clear_content()
            self.title_label.config(text="Турнирные сетки")
            self.highlight_active_button(self.nav_buttons[3])

            if not self.current_tournament:
                messagebox.showinfo("Внимание", "Выберите турнир для просмотра сетки")
                self.show_tournaments()
                return

            header_frame = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            header_frame.pack(fill='x', pady=(0, 20))

            tk.Label(header_frame, text=f"Турнирная сетка: {self.current_tournament.name}",
                     font=('Arial', 24, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(side='left')

            controls_frame = tk.Frame(header_frame, bg=self.colors['bg_dark'])
            controls_frame.pack(side='right')

            # Кнопка импорта команд
            tk.Button(controls_frame, text="➕ ИМПОРТ КОМАНД",
                      command=self.import_teams_to_tournament,
                      bg=self.colors['success'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      padx=15,
                      pady=8,
                      cursor='hand2').pack(side='right', padx=(10, 0))

            # Кнопка автозаполнения
            tk.Button(controls_frame, text="🎲 АВТОЗАПОЛНИТЬ",
                      command=self.auto_fill_results,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      padx=15,
                      pady=8,
                      cursor='hand2').pack(side='right', padx=(10, 0))

            # Выбор формата сетки
            format_frame = tk.Frame(controls_frame, bg=self.colors['bg_dark'])
            format_frame.pack(side='right', padx=(0, 10))

            tk.Label(format_frame, text="Формат:",
                     font=('Arial', 11),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(0, 5))

            self.bracket_format = tk.StringVar(value="Одн. выбывание")
            formats = ["Одн. выбывание", "Дв. выбывание", "Круговая"]

            format_menu = ttk.Combobox(format_frame,
                                       textvariable=self.bracket_format,
                                       values=formats,
                                       state='readonly',
                                       width=15,
                                       font=('Arial', 11))
            format_menu.pack(side='left')
            format_menu.bind('<<ComboboxSelected>>', lambda e: self.draw_dynamic_bracket())

            # Информация о турнире
            info_frame = tk.Frame(self.content_frame, bg=self.colors['card_bg'])
            info_frame.pack(fill='x', pady=(0, 20), ipady=10, ipadx=15)

            tk.Label(info_frame, text=f"Призовой фонд: ${self.current_tournament.prize:,}",
                     font=('Arial', 12, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['warning']).pack(side='left', padx=15)

            tk.Label(info_frame, text=f"Дисциплина: {self.current_tournament.game}",
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left', padx=15)

            tk.Label(info_frame,
                     text=f"Команд: {len(self.current_tournament.teams)}/{self.current_tournament.max_teams}",
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left', padx=15)

            status_colors = {
                'active': self.colors['success'],
                'scheduled': self.colors['info'],
                'finished': self.colors['text_muted'],
                'registration': self.colors['primary']
            }
            status_color = status_colors.get(self.current_tournament.status.value, self.colors['warning'])

            tk.Label(info_frame, text=self.current_tournament.status.value.upper(),
                     font=('Arial', 11, 'bold'),
                     bg=status_color,
                     fg=self.colors['button_text'],
                     padx=10,
                     pady=3).pack(side='right', padx=15)

            # Контейнер для сетки
            self.bracket_container = tk.Frame(self.content_frame, bg=self.colors['card_bg'])
            self.bracket_container.pack(fill='both', expand=True, pady=10)

            # Создаем фрейм для сетки
            self.bracket_frame = tk.Frame(self.bracket_container, bg=self.colors['card_bg'])
            self.bracket_frame.pack(fill='both', expand=True)

            # Отрисовываем сетку
            self.draw_dynamic_bracket()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при отображении страницы сеток: {str(e)}")

    # ========== DASHBOARD ==========

    def show_dashboard(self):
        """Отображение панели управления"""
        try:
            self.clear_content()
            self.title_label.config(text="Панель управления")
            self.highlight_active_button(self.nav_buttons[0])

            dashboard_container = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            dashboard_container.pack(fill='both', expand=True)

            left_column = tk.Frame(dashboard_container, bg=self.colors['bg_dark'])
            left_column.pack(side='left', fill='both', expand=True)

            stats_frame = tk.Frame(left_column, bg=self.colors['bg_dark'])
            stats_frame.pack(fill='x', pady=(0, 30))

            active_tournaments = len([t for t in self.tournaments if t.status == TournamentStatus.ACTIVE])
            total_prize = sum(t.prize for t in self.tournaments if t.status == TournamentStatus.ACTIVE)
            stats = [
                ("АКТИВНЫХ ТУРНИРОВ", str(active_tournaments), self.colors['primary']),
                ("ВСЕГО КОМАНД", str(len(self.teams)), self.colors['info']),
                ("МАТЧЕЙ СЕГОДНЯ", "24", self.colors['warning']),
                ("ПРИЗОВЫЕ ФОНДЫ", f"${total_prize:,}",
                 self.colors['success'])
            ]

            for title, value, color in stats:
                self.create_stat_card(stats_frame, title, value, color)

            actions_frame = tk.Frame(left_column, bg=self.colors['card_bg'])
            actions_frame.pack(fill='x', pady=(0, 30), ipady=20, ipadx=20)

            tk.Label(actions_frame, text="Быстрые действия",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(10, 20), padx=20)

            action_buttons = tk.Frame(actions_frame, bg=self.colors['card_bg'])
            action_buttons.pack(padx=20)

            quick_actions = [
                ("Создать турнир", self.create_tournament_dialog_enhanced, "#FF6900"),
                ("Добавить команду", self.add_team_dialog, "#FF6900"),
                ("Импорт команд", lambda: self.import_teams_to_tournament(), "#FF6900"),
                ("Экспорт данных", self.export_data_enhanced, "#FF6900")
            ]

            for text, command, color in quick_actions:
                tk.Button(action_buttons, text=text, command=command,
                          bg=color,
                          fg=self.colors['button_text'],
                          font=('Arial', 12, 'bold'),
                          bd=0,
                          padx=25,
                          pady=15,
                          cursor='hand2',
                          activebackground=self.colors['primary_light']).pack(side='left', padx=10)

            tk.Label(left_column, text="Активные турниры",
                     font=('Arial', 22, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 15))

            tournaments_frame = tk.Frame(left_column, bg=self.colors['bg_dark'])
            tournaments_frame.pack(fill='both', expand=True)

            canvas = tk.Canvas(tournaments_frame, bg=self.colors['bg_dark'], highlightthickness=0)
            scrollbar = ttk.Scrollbar(tournaments_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            active_tournaments_list = [t for t in self.tournaments
                                       if t.status in [TournamentStatus.ACTIVE, TournamentStatus.SCHEDULED]]
            for tournament in active_tournaments_list[:3]:
                self.create_tournament_card(scrollable_frame, tournament)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            right_column = tk.Frame(dashboard_container, bg=self.colors['bg_dark'], width=350)
            right_column.pack(side='right', fill='both', padx=(20, 0))
            right_column.pack_propagate(False)

            self.create_simple_top_teams_panel(right_column)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при отображении панели управления: {str(e)}")

    def create_simple_top_teams_panel(self, parent):
        """Создание панели топ-команд"""
        try:
            panel_frame = tk.Frame(parent, bg=self.colors['card_bg'])
            panel_frame.pack(fill='both', expand=True, pady=(0, 30))

            header_frame = tk.Frame(panel_frame, bg=self.colors['primary'])
            header_frame.pack(fill='x', ipady=12)

            tk.Label(header_frame, text="🏆 ТОП-5 КОМАНД",
                     font=('Arial', 16, 'bold'),
                     bg=self.colors['primary'],
                     fg=self.colors['button_text']).pack()

            sorted_teams = sorted(self.teams, key=lambda x: x.rating, reverse=True)[:5]

            content_frame = tk.Frame(panel_frame, bg=self.colors['card_bg'])
            content_frame.pack(fill='both', expand=True, padx=15, pady=15)

            for i, team in enumerate(sorted_teams):
                team_frame = tk.Frame(content_frame, bg=self.colors['card_bg'])
                team_frame.pack(fill='x', pady=8)

                place_colors = ['#FFD700', '#C0C0C0', '#CD7F32', '#4169E1', '#32CD32']
                place_color = place_colors[i] if i < len(place_colors) else self.colors['primary']

                place_label = tk.Label(team_frame, text=str(i + 1),
                                       font=('Arial', 14, 'bold'),
                                       bg=place_color,
                                       fg='white',
                                       width=3,
                                       height=1)
                place_label.pack(side='left', padx=(0, 10))

                info_frame = tk.Frame(team_frame, bg=self.colors['card_bg'])
                info_frame.pack(side='left', fill='x', expand=True)

                name_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
                name_frame.pack(fill='x')

                short_name = team.name
                if len(short_name) > 12:
                    short_name = short_name[:10] + ".."

                tk.Label(name_frame, text=short_name,
                         font=('Arial', 12, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary']).pack(side='left')

                tk.Label(name_frame, text=f" [{team.tag}]",
                         font=('Arial', 10),
                         bg=self.colors['card_bg'],
                         fg=self.colors['primary']).pack(side='left', padx=(2, 0))

                stats_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
                stats_frame.pack(fill='x', pady=(2, 0))

                country = team.country
                if len(country) > 10:
                    country = country[:8] + ".."

                tk.Label(stats_frame, text=country,
                         font=('Arial', 9),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_secondary']).pack(side='left')

                winrate = team.wins / (team.wins + team.losses) * 100 if (team.wins + team.losses) > 0 else 0

                stats_text = tk.Frame(stats_frame, bg=self.colors['card_bg'])
                stats_text.pack(side='right')

                tk.Label(stats_text, text=f"{team.wins}W/{team.losses}L",
                         font=('Arial', 9, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary']).pack(side='left')

                tk.Label(stats_text, text=f" {winrate:.0f}%",
                         font=('Arial', 9, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['success'] if winrate > 50 else self.colors['danger']).pack(side='left',
                                                                                                    padx=(5, 0))

                rating_frame = tk.Frame(team_frame, bg=self.colors['card_bg'])
                rating_frame.pack(side='right')

                tk.Label(rating_frame, text=str(team.rating),
                         font=('Arial', 12, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['warning']).pack()

                if i < len(sorted_teams) - 1:
                    tk.Frame(content_frame,
                             bg=self.colors['border'],
                             height=1).pack(fill='x', pady=5)

            view_all_frame = tk.Frame(panel_frame, bg=self.colors['card_bg'])
            view_all_frame.pack(fill='x', pady=(10, 15), padx=15)

            tk.Button(view_all_frame, text="👁 ВСЕ КОМАНДЫ",
                      command=self.show_teams,
                      bg=self.colors['bg_light'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 11),
                      bd=0,
                      padx=20,
                      pady=8,
                      cursor='hand2',
                      activebackground=self.colors['bg_medium']).pack(fill='x')
        except Exception as e:
            print(f"Ошибка создания панели топ-команд: {e}")

    def create_stat_card(self, parent, title, value, color):
        """Создание карточки статистики"""
        try:
            card = tk.Frame(parent, bg=self.colors['card_bg'], width=250, height=140)
            card.pack(side='left', expand=True, fill='both', padx=5)
            card.pack_propagate(False)

            content = tk.Frame(card, bg=self.colors['card_bg'])
            content.pack(expand=True, padx=20)

            tk.Label(content, text=value,
                     font=('Arial', 34, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=color).pack(pady=(10, 5))

            tk.Label(content, text=title,
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack()
        except Exception as e:
            print(f"Ошибка создания карточки статистики: {e}")

    def create_tournament_card(self, parent, tournament):
        """Создание карточки турнира"""
        try:
            card = tk.Frame(parent, bg=self.colors['card_bg'])
            card.pack(fill='x', pady=8, ipady=20, ipadx=20)

            left_frame = tk.Frame(card, bg=self.colors['card_bg'])
            left_frame.pack(side='left', fill='both', expand=True)

            tk.Label(left_frame, text=tournament.name,
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(anchor='w')

            tk.Label(left_frame, text=f"{tournament.game} • {tournament.format}",
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(anchor='w', pady=(5, 0))

            progress_frame = tk.Frame(left_frame, bg=self.colors['card_bg'])
            progress_frame.pack(anchor='w', pady=(10, 0))

            teams_count = len(tournament.teams)
            max_teams = tournament.max_teams
            percentage = (teams_count / max_teams) * 100 if max_teams > 0 else 0

            tk.Label(progress_frame, text=f"Команды: {teams_count}/{max_teams}",
                     font=('Arial', 11),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left')

            progress_bg = tk.Frame(progress_frame, bg=self.colors['bg_light'], width=150, height=8)
            progress_bg.pack(side='left', padx=(10, 5))
            progress_bg.pack_propagate(False)

            progress_fill = tk.Frame(progress_bg, bg=self.colors['primary'],
                                     width=int(150 * percentage / 100))
            progress_fill.pack(side='left', fill='y')

            tk.Label(progress_frame, text=f"{percentage:.0f}%",
                     font=('Arial', 11),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(5, 0))

            right_frame = tk.Frame(card, bg=self.colors['card_bg'])
            right_frame.pack(side='right')

            prize_frame = tk.Frame(right_frame, bg=self.colors['bg_light'])
            prize_frame.pack(pady=5, ipadx=15, ipady=8)

            tk.Label(prize_frame, text="Призовой фонд",
                     font=('Arial', 10),
                     bg=self.colors['bg_light'],
                     fg=self.colors['text_muted']).pack()

            tk.Label(prize_frame, text=f"${tournament.prize:,}",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_light'],
                     fg=self.colors['warning']).pack()

            status_colors = {
                'active': self.colors['success'],
                'scheduled': self.colors['info'],
                'finished': self.colors['text_muted'],
                'registration': self.colors['primary']
            }
            status_color = status_colors.get(tournament.status.value, self.colors['warning'])
            status_frame = tk.Frame(right_frame, bg=status_color)
            status_frame.pack(fill='x', pady=5, ipadx=15, ipady=5)

            status_text_color = self.colors['button_text'] if status_color in [self.colors['primary'],
                                                                               self.colors['success'],
                                                                               self.colors['info'],
                                                                               self.colors['warning']] else self.colors[
                'text_primary']

            tk.Label(status_frame, text=tournament.status.value.upper(),
                     font=('Arial', 10, 'bold'),
                     bg=status_color,
                     fg=status_text_color).pack()

            tk.Button(right_frame, text="УПРАВЛЯТЬ",
                      command=lambda t=tournament: self.manage_tournament(t),
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      padx=25,
                      pady=10,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(pady=5)
        except Exception as e:
            print(f"Ошибка создания карточки турнира: {e}")

    # ========== TOURNAMENTS PAGE ==========

    def show_tournaments(self):
        """Отображение страницы турниров"""
        try:
            self.clear_content()
            self.title_label.config(text="Управление турнирами")
            self.highlight_active_button(self.nav_buttons[1])

            action_frame = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            action_frame.pack(fill='x', pady=(0, 20))

            tk.Button(action_frame, text="+ ДОБАВИТЬ ТУРНИР",
                      command=self.create_tournament_dialog_enhanced,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=25,
                      pady=12,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='right')

            filter_frame = tk.Frame(action_frame, bg=self.colors['bg_dark'])
            filter_frame.pack(side='left')

            tk.Label(filter_frame, text="Статус:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(0, 10))

            status_var = tk.StringVar(value="Все")
            status_menu = ttk.Combobox(filter_frame,
                                       textvariable=status_var,
                                       values=["Все", "Активные", "Запланированные", "Завершенные", "Регистрация"],
                                       state='readonly',
                                       width=15,
                                       font=('Arial', 11))
            status_menu.pack(side='left')

            table_frame = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            table_frame.pack(fill='both', expand=True)

            columns = ('ID', 'Название', 'Дисциплина', 'Формат', 'Команды', 'Приз', 'Статус', 'Дата')

            style = ttk.Style()
            style.configure("Cyber.Treeview",
                            background=self.colors['card_bg'],
                            foreground=self.colors['text_primary'],
                            fieldbackground=self.colors['card_bg'],
                            font=('Arial', 10),
                            rowheight=35,
                            borderwidth=0)

            style.configure("Cyber.Treeview.Heading",
                            background=self.colors['bg_light'],
                            foreground=self.colors['text_primary'],
                            font=('Arial', 11, 'bold'),
                            relief='flat',
                            borderwidth=0)

            style.map("Cyber.Treeview",
                      background=[('selected', self.colors['primary'])],
                      foreground=[('selected', self.colors['button_text'])])

            tree = ttk.Treeview(table_frame, columns=columns, show='headings',
                                height=15, style="Cyber.Treeview")

            col_widths = [80, 250, 120, 150, 100, 120, 120, 120]
            for col, width in zip(columns, col_widths):
                tree.heading(col, text=col)
                tree.column(col, width=width, anchor='center')

            for tournament in self.tournaments:
                tree.insert('', 'end', values=(
                    tournament.id,
                    tournament.name,
                    tournament.game,
                    tournament.format,
                    f"{len(tournament.teams)}/{tournament.max_teams}",
                    f"${tournament.prize:,}",
                    tournament.status.value.upper(),
                    tournament.start_date
                ))

            scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)

            tree.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при отображении страницы турниров: {str(e)}")

    # ========== TEAMS PAGE ==========

    def show_teams(self):
        """Отображение страницы команд"""
        try:
            self.clear_content()
            self.title_label.config(text="Управление командами")
            self.highlight_active_button(self.nav_buttons[2])

            action_frame = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            action_frame.pack(fill='x', pady=(0, 20))

            tk.Button(action_frame, text="+ ДОБАВИТЬ КОМАНДУ",
                      command=self.add_team_dialog,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=25,
                      pady=12,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='right')

            tk.Button(action_frame, text="📁 ИМПОРТИРОВАТЬ КОМАНДЫ",
                      command=lambda: self.import_teams_from_file(),
                      bg=self.colors['info'],
                      fg=self.colors['button_text'],
                      font=('Arial', 12, 'bold'),
                      bd=0,
                      padx=25,
                      pady=12,
                      cursor='hand2').pack(side='right', padx=10)

            filter_frame = tk.Frame(action_frame, bg=self.colors['bg_dark'])
            filter_frame.pack(side='left')

            tk.Label(filter_frame, text="Сортировка:",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(0, 10))

            sort_var = tk.StringVar(value="По рейтингу")
            sort_menu = ttk.Combobox(filter_frame,
                                     textvariable=sort_var,
                                     values=["По рейтингу", "По названию", "По стране", "По победам"],
                                     state='readonly',
                                     width=15,
                                     font=('Arial', 11))
            sort_menu.pack(side='left')

            teams_frame = tk.Frame(self.content_frame, bg=self.colors['bg_dark'])
            teams_frame.pack(fill='both', expand=True)

            canvas = tk.Canvas(teams_frame, bg=self.colors['bg_dark'], highlightthickness=0)
            scrollbar = ttk.Scrollbar(teams_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            # Сортируем команды
            sorted_teams = self.teams.copy()
            sort_by = sort_var.get()
            if sort_by == "По рейтингу":
                sorted_teams.sort(key=lambda x: x.rating, reverse=True)
            elif sort_by == "По названию":
                sorted_teams.sort(key=lambda x: x.name)
            elif sort_by == "По стране":
                sorted_teams.sort(key=lambda x: x.country)
            elif sort_by == "По победам":
                sorted_teams.sort(key=lambda x: x.wins, reverse=True)

            for i in range(0, len(sorted_teams), 2):
                row_frame = tk.Frame(scrollable_frame, bg=self.colors['bg_dark'])
                row_frame.pack(fill='x', pady=10)

                for j in range(2):
                    if i + j < len(sorted_teams):
                        team = sorted_teams[i + j]
                        self.create_team_detail_card(row_frame, team)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при отображении страницы команд: {str(e)}")

    def create_team_detail_card(self, parent, team):
        """Создание карточки команды"""
        try:
            card = tk.Frame(parent, bg=self.colors['card_bg'], width=400, height=220)
            card.pack(side='left', expand=True, fill='both', padx=5)
            card.pack_propagate(False)

            top_frame = tk.Frame(card, bg=self.colors['card_bg'])
            top_frame.pack(fill='x', padx=20, pady=(20, 10))

            tk.Label(top_frame, text=team.name,
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left')

            tk.Label(top_frame, text=f"[{team.tag}]",
                     font=('Arial', 14),
                     bg=self.colors['card_bg'],
                     fg=self.colors['primary']).pack(side='left', padx=(10, 0))

            tk.Label(top_frame, text=team.country,
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(side='right')

            players_frame = tk.Frame(card, bg=self.colors['card_bg'])
            players_frame.pack(fill='x', padx=20, pady=10)

            for player in team.players[:3]:  # Показываем только первых 3 игроков
                player_label = tk.Label(players_frame, text=f"• {player}",
                                        font=('Arial', 11),
                                        bg=self.colors['card_bg'],
                                        fg=self.colors['text_primary'])
                player_label.pack(side='left', padx=(0, 15))

            if len(team.players) > 3:
                tk.Label(players_frame, text=f"... +{len(team.players) - 3}",
                         font=('Arial', 11),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_muted']).pack(side='left')

            bottom_frame = tk.Frame(card, bg=self.colors['bg_light'])
            bottom_frame.pack(fill='x', side='bottom', ipady=10)

            stats = [
                ("РЕЙТИНГ", str(team.rating), self.colors['text_primary']),
                ("ПОБЕДЫ", str(team.wins), self.colors['success']),
                ("ПОРАЖЕНИЯ", str(team.losses), self.colors['danger']),
                ("ВИНРЕЙТ",
                 f"{(team.wins / (team.wins + team.losses) * 100):.1f}%" if (team.wins + team.losses) > 0 else "0%",
                 self.colors['primary'])
            ]

            for title, value, color in stats:
                stat_frame = tk.Frame(bottom_frame, bg=self.colors['bg_light'])
                stat_frame.pack(side='left', expand=True, fill='both')

                tk.Label(stat_frame, text=title,
                         font=('Arial', 9),
                         bg=self.colors['bg_light'],
                         fg=self.colors['text_muted']).pack()

                tk.Label(stat_frame, text=value,
                         font=('Arial', 14, 'bold'),
                         bg=self.colors['bg_light'],
                         fg=color).pack()
        except Exception as e:
            print(f"Ошибка создания карточки команды: {e}")

    # ========== SETTINGS PAGE ==========

    def show_settings(self):
        """Отображение страницы настроек"""
        try:
            self.clear_content()
            self.title_label.config(text="Настройки системы")
            self.highlight_active_button(self.nav_buttons[4])

            notebook = ttk.Notebook(self.content_frame)
            notebook.pack(fill='both', expand=True)

            tournament_settings = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(tournament_settings, text="Турниры")

            self.create_tournament_settings(tournament_settings)

            team_settings = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(team_settings, text="Команды")

            self.create_team_settings(team_settings)

            system_settings = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(system_settings, text="Система")

            self.create_system_settings(system_settings)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при отображении настроек: {str(e)}")

    def create_tournament_settings(self, parent):
        """Создание настроек турниров"""
        try:
            settings_frame = tk.Frame(parent, bg=self.colors['card_bg'])
            settings_frame.pack(fill='both', expand=True, padx=20, pady=20)

            settings = [
                ("Автоматическое создание сетки", tk.BooleanVar(value=True)),
                ("Автопродвижение победителей", tk.BooleanVar(value=True)),
                ("Уведомлять о начале матчей", tk.BooleanVar(value=True)),
                ("Минимальный призовой фонд", tk.StringVar(value="1000")),
                ("Максимальное количество команд", tk.StringVar(value="32"))
            ]

            for i, (label, var) in enumerate(settings):
                self.create_setting_row(settings_frame, label, var, i)
        except Exception as e:
            print(f"Ошибка создания настроек турниров: {e}")

    def create_team_settings(self, parent):
        """Создание настроек команд"""
        try:
            settings_frame = tk.Frame(parent, bg=self.colors['card_bg'])
            settings_frame.pack(fill='both', expand=True, padx=20, pady=20)

            settings = [
                ("Требовать подтверждение email", tk.BooleanVar(value=True)),
                ("Минимальный рейтинг команды", tk.StringVar(value="1000")),
                ("Максимальное количество игроков", tk.StringVar(value="7")),
                ("Автоматическая проверка банов", tk.BooleanVar(value=True))
            ]

            for i, (label, var) in enumerate(settings):
                self.create_setting_row(settings_frame, label, var, i)
        except Exception as e:
            print(f"Ошибка создания настроек команд: {e}")

    def create_system_settings(self, parent):
        """Создание системных настроек"""
        try:
            settings_frame = tk.Frame(parent, bg=self.colors['card_bg'])
            settings_frame.pack(fill='both', expand=True, padx=20, pady=20)

            settings = [
                ("Язык интерфейса", tk.StringVar(value="Русский")),
                ("Часовой пояс", tk.StringVar(value="Москва (+3 GMT)")),
                ("Автосохранение", tk.BooleanVar(value=True)),
                ("Интервал автосохранения (мин)", tk.StringVar(value="5"))
            ]

            for i, (label, var) in enumerate(settings):
                self.create_setting_row(settings_frame, label, var, i)

            tk.Button(settings_frame, text="СОХРАНИТЬ НАСТРОЙКИ",
                      command=self.save_settings,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 14, 'bold'),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(pady=50)
        except Exception as e:
            print(f"Ошибка создания системных настроек: {e}")

    def save_settings(self):
        """Сохранение настроек"""
        messagebox.showinfo("Настройки", "Настройки сохранены!")

    def create_setting_row(self, parent, label, var, row):
        """Создание строки настройки"""
        try:
            frame = tk.Frame(parent, bg=self.colors['card_bg'])
            frame.pack(fill='x', pady=15)

            tk.Label(frame, text=label,
                     font=('Arial', 13),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left')

            if isinstance(var, tk.BooleanVar):
                tk.Checkbutton(frame, variable=var,
                               bg=self.colors['card_bg'],
                               activebackground=self.colors['card_bg'],
                               selectcolor=self.colors['primary']).pack(side='right')
            else:
                entry = tk.Entry(frame, textvariable=var,
                                 bg=self.colors['bg_light'],
                                 fg=self.colors['text_primary'],
                                 font=('Arial', 12),
                                 bd=0,
                                 width=20)
                entry.pack(side='right')
        except Exception as e:
            print(f"Ошибка создания строки настройки: {e}")

    # ========== DIALOGS ==========

    def create_tournament_dialog_enhanced(self):
        """Улучшенный диалог создания турнира"""
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Создание нового турнира")
            dialog.geometry("700x850")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(dialog, text="Создание турнира",
                     font=('Arial', 24, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=(30, 20))

            form_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            form_frame.pack(fill='both', expand=True, padx=50)

            entries = {}

            # Название турнира
            name_entry = ValidatedEntry(form_frame, "Название турнира*", "text",
                                        required=True, min_val=3, max_val=50,
                                        field_name="Название турнира")
            name_entry.pack(fill='x', pady=(0, 10))
            entries['Название'] = name_entry

            # Дисциплина
            game_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            game_frame.pack(fill='x', pady=(0, 10))

            tk.Label(game_frame, text="Дисциплина*",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 5))

            game_var = tk.StringVar(value="CS:GO 2")
            game_combo = ttk.Combobox(game_frame,
                                      textvariable=game_var,
                                      values=["CS:GO 2", "Dota 2", "Valorant", "League of Legends", "PUBG"],
                                      state='readonly',
                                      font=('Arial', 12))
            game_combo.pack(fill='x', ipady=8)
            entries['Дисциплина'] = game_var

            # Формат турнира
            format_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
            format_frame.pack(fill='x', pady=(0, 10))

            tk.Label(format_frame, text="Формат турнира*",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 5))

            format_var = tk.StringVar(value="Однократное выбывание")
            format_combo = ttk.Combobox(format_frame,
                                        textvariable=format_var,
                                        values=["Однократное выбывание", "Двойное выбывание", "Круговой"],
                                        state='readonly',
                                        font=('Arial', 12))
            format_combo.pack(fill='x', ipady=8)
            entries['Формат'] = format_var

            # Количество команд
            teams_entry = ValidatedEntry(form_frame, "Количество команд*", "integer",
                                         required=True, min_val=2, max_val=64,
                                         field_name="Количество команд")
            teams_entry.set(16)
            teams_entry.pack(fill='x', pady=(0, 10))
            entries['Команды'] = teams_entry

            # Призовой фонд
            prize_entry = ValidatedEntry(form_frame, "Призовой фонд ($)*", "integer",
                                         required=True, min_val=0, max_val=10000000,
                                         field_name="Призовой фонд")
            prize_entry.set(1000)
            prize_entry.pack(fill='x', pady=(0, 10))
            entries['Приз'] = prize_entry

            # Дата начала
            start_date_entry = ValidatedEntry(form_frame, "Дата начала*", "date",
                                              required=True, field_name="Дата начала")
            start_date_entry.set(datetime.datetime.now().strftime("%Y-%m-%d"))
            start_date_entry.pack(fill='x', pady=(0, 10))
            entries['Дата начала'] = start_date_entry

            # Дата окончания
            end_date_entry = ValidatedEntry(form_frame, "Дата окончания", "date",
                                            required=False, field_name="Дата окончания")
            end_date_entry.set((datetime.datetime.now() + datetime.timedelta(days=7)).strftime("%Y-%m-%d"))
            end_date_entry.pack(fill='x', pady=(0, 10))
            entries['Дата окончания'] = end_date_entry

            # Описание
            tk.Label(form_frame, text="Описание",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(10, 5))

            description_text = tk.Text(form_frame,
                                       bg=self.colors['bg_light'],
                                       fg=self.colors['text_primary'],
                                       font=('Arial', 12),
                                       height=4,
                                       bd=0,
                                       wrap='word')
            description_text.pack(fill='x', ipady=8)
            description_text.insert("1.0", "Профессиональный турнир")
            entries['Описание'] = description_text

            # Правила
            tk.Label(form_frame, text="Правила",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(10, 5))

            rules_text = tk.Text(form_frame,
                                 bg=self.colors['bg_light'],
                                 fg=self.colors['text_primary'],
                                 font=('Arial', 12),
                                 height=3,
                                 bd=0,
                                 wrap='word')
            rules_text.pack(fill='x', ipady=8)
            rules_text.insert("1.0", "Стандартные правила турнира")
            entries['Правила'] = rules_text

            # Кнопка автозаполнения
            tk.Button(form_frame, text="✨ Автозаполнить",
                      command=lambda: self.auto_fill_tournament_fields(entries),
                      bg=self.colors['warning'],
                      fg=self.colors['bg_dark'],
                      font=('Arial', 11),
                      bd=0,
                      padx=20,
                      pady=8,
                      cursor='hand2').pack(pady=10, anchor='w')

            button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            button_frame.pack(pady=30)

            tk.Button(button_frame, text="СОЗДАТЬ ТУРНИР",
                      command=lambda: self.save_new_tournament(entries, dialog),
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 14, 'bold'),
                      bd=0,
                      padx=40,
                      pady=15,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='left', padx=10)

            tk.Button(button_frame, text="ОТМЕНА",
                      command=dialog.destroy,
                      bg=self.colors['bg_medium'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 14),
                      bd=0,
                      padx=40,
                      pady=15,
                      cursor='hand2').pack(side='left', padx=10)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога создания турнира: {str(e)}")

    def auto_fill_tournament_fields(self, entries):
        """Автозаполнение полей турнира"""
        try:
            tournament_names = [
                "Cyber Arena Championship",
                "Pro Gaming Tournament",
                "Esports Masters",
                "Champions League",
                "Grand Tournament"
            ]

            games = ["CS:GO 2", "Dota 2", "Valorant", "League of Legends", "PUBG"]
            formats = ["Однократное выбывание", "Двойное выбывание", "Круговой"]

            if 'Название' in entries:
                entries['Название'].set(
                    f"{random.choice(tournament_names)} {datetime.datetime.now().year}"
                )

            if 'Дисциплина' in entries:
                entries['Дисциплина'].set(random.choice(games))

            if 'Формат' in entries:
                entries['Формат'].set(random.choice(formats))

            if 'Команды' in entries:
                entries['Команды'].set(str(random.choice([8, 16, 32])))

            if 'Приз' in entries:
                entries['Приз'].set(str(random.choice([1000, 5000, 10000, 25000, 50000])))

            start_date = datetime.datetime.now() + datetime.timedelta(days=random.randint(7, 30))
            end_date = start_date + datetime.timedelta(days=random.randint(3, 7))

            if 'Дата начала' in entries:
                entries['Дата начала'].set(start_date.strftime("%Y-%m-%d"))

            if 'Дата окончания' in entries:
                entries['Дата окончания'].set(end_date.strftime("%Y-%m-%d"))

            if 'Описание' in entries:
                entries['Описание'].delete("1.0", tk.END)
                entries['Описание'].insert("1.0",
                                           f"Профессиональный турнир по {random.choice(games)} с участием лучших команд мира."
                                           )
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при автозаполнении: {str(e)}")

    def save_new_tournament(self, entries, dialog):
        """Сохранение нового турнира"""
        try:
            # Валидация всех полей
            valid = True
            for key, entry in entries.items():
                if hasattr(entry, 'is_valid_field'):
                    if not entry.is_valid_field():
                        valid = False
                        break

            if not valid:
                messagebox.showwarning("Ошибка валидации",
                                       "Проверьте правильность заполнения всех полей")
                return

            tournament_id = f"T{len(self.tournaments) + 1:03d}"

            # Получаем значения из полей
            name = entries['Название'].get()
            game = entries['Дисциплина'].get()
            format_type = entries['Формат'].get()
            max_teams = int(entries['Команды'].get())
            prize = int(entries['Приз'].get())
            start_date = entries['Дата начала'].get()
            end_date = entries['Дата окончания'].get() if entries['Дата окончания'].get() else start_date

            # Проверка дат
            if end_date and end_date < start_date:
                messagebox.showwarning("Ошибка", "Дата окончания не может быть раньше даты начала")
                return

            new_tournament = Tournament(
                id=tournament_id,
                name=name,
                game=game,
                format=format_type,
                max_teams=max_teams,
                prize=prize,
                start_date=start_date,
                end_date=end_date,
                status=TournamentStatus.REGISTRATION,
                teams=[],
                description=entries['Описание'].get("1.0", "end-1c") if entries.get('Описание') else "",
                matches=[],
                bracket={},
                rules=entries['Правила'].get("1.0", "end-1c") if entries.get('Правила') else "",
                organizer="Cyber Arena"
            )

            self.tournaments.append(new_tournament)
            self.update_tournament_menu()
            self.current_tournament = new_tournament

            self.data_modified = True
            self.save_data()

            messagebox.showinfo("Успех", f"Турнир '{new_tournament.name}' успешно создан!")
            dialog.destroy()
            self.show_tournaments()

        except ValueError as e:
            messagebox.showerror("Ошибка", f"Проверьте правильность ввода числовых значений: {str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при создании турнира: {str(e)}")

    def add_team_dialog(self):
        """Диалог добавления команды"""
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Добавление новой команды")
            dialog.geometry("600x750")
            dialog.configure(bg=self.colors['bg_dark'])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(dialog, text="Добавление команды",
                     font=('Arial', 24, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(pady=(30, 20))

            form_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            form_frame.pack(fill='both', expand=True, padx=50)

            entries = {}

            # Название команды
            name_entry = ValidatedEntry(form_frame, "Название команды*", "text",
                                        required=True, min_val=2, max_val=50,
                                        field_name="Название команды")
            name_entry.pack(fill='x', pady=(0, 10))
            entries['Название'] = name_entry

            # Тег команды
            tag_entry = ValidatedEntry(form_frame, "Тег (аббревиатура)*", "tag",
                                       required=True, field_name="Тег")
            tag_entry.pack(fill='x', pady=(0, 10))
            entries['Тег'] = tag_entry

            # Страна
            country_entry = ValidatedEntry(form_frame, "Страна", "country",
                                           required=False, min_val=2, max_val=50)
            country_entry.set("Россия")
            country_entry.pack(fill='x', pady=(0, 10))
            entries['Страна'] = country_entry

            # Рейтинг
            rating_entry = ValidatedEntry(form_frame, "Рейтинг (1000-3000)", "integer",
                                          required=True, min_val=1000, max_val=3000,
                                          field_name="Рейтинг")
            rating_entry.set("1500")
            rating_entry.pack(fill='x', pady=(0, 10))
            entries['Рейтинг'] = rating_entry

            # Состав команды
            tk.Label(form_frame, text="Состав команды (5 игроков)*",
                     font=('Arial', 12),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(10, 5))

            player_entries = []
            default_players = ["s1mple", "ZywOo", "NiKo", "donk", "m0NESY"]
            for i in range(5):
                player_frame = tk.Frame(form_frame, bg=self.colors['bg_dark'])
                player_frame.pack(fill='x', pady=3)

                tk.Label(player_frame, text=f"Игрок {i + 1}:",
                         font=('Arial', 11),
                         bg=self.colors['bg_dark'],
                         fg=self.colors['text_secondary']).pack(side='left', padx=(0, 10))

                player_entry = ValidatedEntry(player_frame, "", "text",
                                              required=False, min_val=2, max_val=30,
                                              field_name=f"Игрок {i + 1}")
                player_entry.set(default_players[i] if i < len(default_players) else f"Player{i + 1}")
                player_entry.pack(side='left', fill='x', expand=True)
                player_entries.append(player_entry)

            button_frame = tk.Frame(dialog, bg=self.colors['bg_dark'])
            button_frame.pack(pady=30)

            tk.Button(button_frame, text="ДОБАВИТЬ КОМАНДУ",
                      command=lambda: self.save_new_team(entries, player_entries, dialog),
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 14, 'bold'),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='left', padx=10)

            tk.Button(button_frame, text="ОТМЕНА",
                      command=dialog.destroy,
                      bg=self.colors['bg_medium'],
                      fg=self.colors['text_primary'],
                      font=('Arial', 14),
                      bd=0,
                      padx=30,
                      pady=15,
                      cursor='hand2').pack(side='left', padx=10)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии диалога добавления команды: {str(e)}")

    def save_new_team(self, entries, player_entries, dialog):
        """Сохранение новой команды"""
        try:
            # Валидация всех полей
            valid = True
            for key, entry in entries.items():
                if hasattr(entry, 'is_valid_field') and not entry.is_valid_field():
                    valid = False
                    break

            # Проверяем игроков (хотя бы 3 заполнены)
            filled_players = 0
            players = []
            for player_entry in player_entries:
                if player_entry.get().strip():
                    filled_players += 1
                    players.append(player_entry.get().strip())
                else:
                    players.append(f"Player{len(players) + 1}")

            if filled_players < 3:
                messagebox.showwarning("Ошибка", "Должно быть заполнено минимум 3 игрока")
                return

            if not valid:
                messagebox.showwarning("Ошибка валидации",
                                       "Проверьте правильность заполнения всех полей")
                return

            team_id = f"TM{len(self.teams) + 1:03d}"

            new_team = Team(
                id=team_id,
                name=entries['Название'].get(),
                tag=entries['Тег'].get().upper(),
                country=entries['Страна'].get() or "Россия",
                rating=int(entries['Рейтинг'].get()),
                players=players,
                wins=0,
                losses=0,
                tournaments=[],
                created_date=datetime.datetime.now().strftime("%Y-%m-%d")
            )

            self.teams.append(new_team)
            self.data_modified = True
            self.save_data()

            messagebox.showinfo("Успех", f"Команда '{new_team.name}' успешно добавлена!")
            dialog.destroy()
            self.show_teams()

        except ValueError as e:
            messagebox.showerror("Ошибка", f"Проверьте правильность ввода числовых значений: {str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при добавлении команды: {str(e)}")

    # ========== OTHER METHODS ==========

    def manage_tournament(self, tournament):
        """Управление турниром"""
        try:
            self.current_tournament = tournament

            manage_window = tk.Toplevel(self.root)
            manage_window.title(f"Управление турниром: {tournament.name}")
            manage_window.geometry("1200x800")
            manage_window.configure(bg=self.colors['bg_dark'])
            manage_window.transient(self.root)

            notebook = ttk.Notebook(manage_window)
            notebook.pack(fill='both', expand=True, padx=10, pady=10)

            info_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(info_tab, text="Информация")

            teams_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(teams_tab, text="Команды")

            matches_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
            notebook.add(matches_tab, text="Матчи")

            self.fill_tournament_info(info_tab, tournament)
            self.fill_tournament_teams(teams_tab, tournament)
            self.fill_tournament_matches(matches_tab, tournament)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при открытии управления турниром: {str(e)}")

    def fill_tournament_info(self, parent, tournament):
        """Заполнение информации о турнире"""
        try:
            info_frame = tk.Frame(parent, bg=self.colors['card_bg'])
            info_frame.pack(fill='both', expand=True, padx=20, pady=20)

            info_fields = [
                ("ID турнира:", tournament.id),
                ("Название:", tournament.name),
                ("Дисциплина:", tournament.game),
                ("Формат:", tournament.format),
                ("Статус:", tournament.status.value),
                ("Призовой фонд:", f"${tournament.prize:,}"),
                ("Дата начала:", tournament.start_date),
                ("Дата окончания:", tournament.end_date),
                ("Количество команд:", f"{len(tournament.teams)}/{tournament.max_teams}"),
                ("Организатор:", tournament.organizer)
            ]

            for i, (label, value) in enumerate(info_fields):
                row_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
                row_frame.pack(fill='x', pady=8)

                tk.Label(row_frame, text=label,
                         font=('Arial', 13, 'bold'),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_primary'],
                         width=20,
                         anchor='w').pack(side='left')

                tk.Label(row_frame, text=value,
                         font=('Arial', 13),
                         bg=self.colors['card_bg'],
                         fg=self.colors['text_secondary']).pack(side='left')

            desc_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
            desc_frame.pack(fill='x', pady=20)

            tk.Label(desc_frame, text="Описание:",
                     font=('Arial', 13, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 10))

            desc_text = tk.Text(desc_frame,
                                bg=self.colors['bg_light'],
                                fg=self.colors['text_primary'],
                                font=('Arial', 12),
                                height=6,
                                wrap='word',
                                bd=0)
            desc_text.pack(fill='x')
            desc_text.insert("1.0", tournament.description if tournament.description else 'Нет описания')
            desc_text.config(state='disabled')

            rules_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
            rules_frame.pack(fill='x', pady=20)

            tk.Label(rules_frame, text="Правила:",
                     font=('Arial', 13, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(anchor='w', pady=(0, 10))

            rules_text = tk.Text(rules_frame,
                                 bg=self.colors['bg_light'],
                                 fg=self.colors['text_primary'],
                                 font=('Arial', 12),
                                 height=4,
                                 wrap='word',
                                 bd=0)
            rules_text.pack(fill='x')
            rules_text.insert("1.0", tournament.rules if tournament.rules else 'Стандартные правила')
            rules_text.config(state='disabled')
        except Exception as e:
            print(f"Ошибка заполнения информации о турнире: {e}")

    def fill_tournament_teams(self, parent, tournament):
        """Заполнение списка команд турнира"""
        try:
            header_frame = tk.Frame(parent, bg=self.colors['bg_dark'])
            header_frame.pack(fill='x', padx=20, pady=10)

            tk.Label(header_frame, text=f"Команды турнира ({len(tournament.teams)}/{tournament.max_teams})",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(side='left')

            tk.Button(header_frame, text="+ Добавить команду",
                      command=lambda: self.import_teams_to_tournament(),
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      padx=15,
                      pady=8,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='right')

            teams_frame = tk.Frame(parent, bg=self.colors['bg_dark'])
            teams_frame.pack(fill='both', expand=True, padx=20)

            if not tournament.teams:
                tk.Label(teams_frame, text="Нет команд в турнире",
                         font=('Arial', 14),
                         bg=self.colors['bg_dark'],
                         fg=self.colors['text_secondary']).pack(expand=True)
                return

            # Создаем canvas для прокрутки
            canvas = tk.Canvas(teams_frame, bg=self.colors['bg_dark'], highlightthickness=0)
            scrollbar = ttk.Scrollbar(teams_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            for team_name in tournament.teams:
                team = next((t for t in self.teams if t.name == team_name), None)
                if team:
                    self.create_tournament_team_card(scrollable_frame, team)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
        except Exception as e:
            print(f"Ошибка заполнения списка команд: {e}")

    def create_tournament_team_card(self, parent, team):
        """Создание карточки команды в турнире"""
        try:
            card = tk.Frame(parent, bg=self.colors['card_bg'])
            card.pack(fill='x', pady=5, ipady=10, ipadx=15)

            tk.Label(card, text=team.name,
                     font=('Arial', 14, 'bold'),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_primary']).pack(side='left', padx=(10, 20))

            tk.Label(card, text=f"[{team.tag}]",
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['primary']).pack(side='left', padx=(0, 20))

            tk.Label(card, text=f"Рейтинг: {team.rating}",
                     font=('Arial', 12),
                     bg=self.colors['card_bg'],
                     fg=self.colors['text_secondary']).pack(side='left', padx=(0, 20))

            # Кнопка удаления
            def remove_team():
                if messagebox.askyesno("Подтверждение",
                                       f"Удалить команду {team.name} из турнира?"):
                    try:
                        self.current_tournament.teams.remove(team.name)
                        self.data_modified = True
                        card.destroy()
                        messagebox.showinfo("Успех", f"Команда {team.name} удалена из турнира")
                    except Exception as e:
                        messagebox.showerror("Ошибка", f"Не удалось удалить команду: {str(e)}")

            tk.Button(card, text="УДАЛИТЬ",
                      command=remove_team,
                      bg=self.colors['danger'],
                      fg=self.colors['button_text'],
                      font=('Arial', 10, 'bold'),
                      bd=0,
                      padx=15,
                      pady=5,
                      cursor='hand2').pack(side='right')
        except Exception as e:
            print(f"Ошибка создания карточки команды: {e}")

    def fill_tournament_matches(self, parent, tournament):
        """Заполнение списка матчей турнира"""
        try:
            header_frame = tk.Frame(parent, bg=self.colors['bg_dark'])
            header_frame.pack(fill='x', padx=20, pady=10)

            tk.Label(header_frame, text="Матчи турнира",
                     font=('Arial', 18, 'bold'),
                     bg=self.colors['bg_dark'],
                     fg=self.colors['text_primary']).pack(side='left')

            tk.Button(header_frame, text="Сгенерировать матчи",
                      command=self.generate_bracket,
                      bg=self.colors['primary'],
                      fg=self.colors['button_text'],
                      font=('Arial', 11, 'bold'),
                      bd=0,
                      padx=15,
                      pady=8,
                      cursor='hand2',
                      activebackground=self.colors['primary_light']).pack(side='right')

            matches_frame = tk.Frame(parent, bg=self.colors['bg_dark'])
            matches_frame.pack(fill='both', expand=True, padx=20)

            if tournament.matches:
                # Создаем canvas для прокрутки
                canvas = tk.Canvas(matches_frame, bg=self.colors['bg_dark'], highlightthickness=0)
                scrollbar = ttk.Scrollbar(matches_frame, orient="vertical", command=canvas.yview)
                scrollable_frame = tk.Frame(canvas, bg=self.colors['bg_dark'])

                scrollable_frame.bind(
                    "<Configure>",
                    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
                )

                canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
                canvas.configure(yscrollcommand=scrollbar.set)

                for match in tournament.matches:
                    match_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
                    match_frame.pack(fill='x', pady=5, padx=10, ipady=8)

                    info_frame = tk.Frame(match_frame, bg=self.colors['card_bg'])
                    info_frame.pack(fill='x', padx=15)

                    tk.Label(info_frame, text=f"Матч {match.get('id', 'N/A')}:",
                             font=('Arial', 12, 'bold'),
                             bg=self.colors['card_bg'],
                             fg=self.colors['primary']).pack(side='left', padx=(0, 15))

                    tk.Label(info_frame, text=f"{match.get('team1', 'TBD')} vs {match.get('team2', 'TBD')}",
                             font=('Arial', 12),
                             bg=self.colors['card_bg'],
                             fg=self.colors['text_primary']).pack(side='left')

                    if match.get('winner'):
                        tk.Label(info_frame, text=f"🏆 {match['winner']}",
                                 font=('Arial', 12, 'bold'),
                                 bg=self.colors['card_bg'],
                                 fg=self.colors['success']).pack(side='right', padx=10)

                    if match.get('score1') is not None and match.get('score2') is not None:
                        score_frame = tk.Frame(info_frame, bg=self.colors['card_bg'])
                        score_frame.pack(side='right', padx=10)

                        score_color = self.colors['success'] if match.get('score1', 0) > match.get('score2', 0) else \
                        self.colors['danger']
                        tk.Label(score_frame, text=f"{match.get('score1', 0)}-{match.get('score2', 0)}",
                                 font=('Arial', 12, 'bold'),
                                 bg=self.colors['card_bg'],
                                 fg=score_color).pack()

                canvas.pack(side="left", fill="both", expand=True)
                scrollbar.pack(side="right", fill="y")
            else:
                tk.Label(matches_frame, text="Матчи будут сгенерированы после начала турнира",
                         font=('Arial', 14),
                         bg=self.colors['bg_dark'],
                         fg=self.colors['text_secondary']).pack(expand=True)
        except Exception as e:
            print(f"Ошибка заполнения списка матчей: {e}")

    def generate_bracket(self):
        """Генерация сетки турнира"""
        try:
            if not self.current_tournament:
                messagebox.showinfo("Внимание", "Выберите турнир для генерации сетки")
                return

            if len(self.current_tournament.teams) < 2:
                messagebox.showwarning("Ошибка", "Недостаточно команд для генерации сетки (минимум 2)")
                return

            matches = []
            teams = self.current_tournament.teams

            if "выбывание" in self.current_tournament.format.lower():
                # Случайная жеребьевка
                import random
                shuffled_teams = teams.copy()
                random.shuffle(shuffled_teams)

                for i in range(0, len(shuffled_teams), 2):
                    if i + 1 < len(shuffled_teams):
                        match = {
                            'id': f"M{len(matches) + 1:03d}",
                            'team1': shuffled_teams[i],
                            'team2': shuffled_teams[i + 1],
                            'round': 1,
                            'status': 'scheduled',
                            'winner': None,
                            'score1': 0,
                            'score2': 0,
                            'date': datetime.datetime.now().strftime("%Y-%m-%d")
                        }
                        matches.append(match)
                    else:
                        # Команда проходит дальше автоматически
                        match = {
                            'id': f"M{len(matches) + 1:03d}",
                            'team1': shuffled_teams[i],
                            'team2': 'BYE',
                            'round': 1,
                            'status': 'walkover',
                            'winner': shuffled_teams[i],
                            'score1': 1,
                            'score2': 0,
                            'date': datetime.datetime.now().strftime("%Y-%m-%d")
                        }
                        matches.append(match)

            elif "круговой" in self.current_tournament.format.lower():
                # Круговая система
                for i in range(len(teams)):
                    for j in range(i + 1, len(teams)):
                        match = {
                            'id': f"M{len(matches) + 1:03d}",
                            'team1': teams[i],
                            'team2': teams[j],
                            'round': 1,
                            'status': 'scheduled',
                            'winner': None,
                            'score1': 0,
                            'score2': 0,
                            'date': datetime.datetime.now().strftime("%Y-%m-%d")
                        }
                        matches.append(match)

            self.current_tournament.matches = matches
            self.data_modified = True
            self.save_data()

            messagebox.showinfo("Успех", f"Сетка турнира сгенерирована! Создано {len(matches)} матчей.")
            self.show_brackets_improved()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при генерации сетки: {str(e)}")

    def on_tournament_select(self, event):
        """Обработка выбора турнира"""
        try:
            selected_name = self.tournament_var.get()
            self.current_tournament = next((t for t in self.tournaments if t.name == selected_name), None)

            if hasattr(self, 'current_page') and self.current_page == self.nav_buttons[3]:
                self.draw_dynamic_bracket()
        except Exception as e:
            print(f"Ошибка при выборе турнира: {e}")

    def clear_content(self):
        """Очистка содержимого"""
        try:
            for widget in self.content_frame.winfo_children():
                widget.destroy()
        except Exception as e:
            print(f"Ошибка очистки содержимого: {e}")

    def auto_fill_results(self):
        """Автозаполнение результатов"""
        try:
            if messagebox.askyesno("Автозаполнение",
                                   "Заполнить сетку случайными результатами?\nЭто действие нельзя отменить."):
                self.draw_dynamic_bracket()
                messagebox.showinfo("Готово", "Результаты успешно сгенерированы!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка при автозаполнении: {str(e)}")

    def on_closing(self):
        """Обработка закрытия окна"""
        try:
            if self.data_modified:
                result = messagebox.askyesnocancel("Сохранение",
                                                   "Данные были изменены. Сохранить перед выходом?")
                if result is True:  # Да
                    self.save_data()
                elif result is None:  # Отмена
                    return

            self.auto_saver.stop()
            self.root.destroy()
        except Exception as e:
            print(f"Ошибка при закрытии: {e}")
            self.root.destroy()


# ========== MAIN FUNCTION ==========
def main():
    """Главная функция запуска приложения"""
    try:
        root = tk.Tk()
        root.title("Cyber Arena")

        # Установка размера и центрирование
        root.geometry("1600x900")

        # Настройка стилей
        style = ttk.Style()
        style.theme_use('clam')

        # Создание приложения
        app = TournamentMasterPro(root)

        # Центрирование окна
        root.update_idletasks()
        width = root.winfo_width()
        height = root.winfo_height()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')

        root.mainloop()
    except Exception as e:
        messagebox.showerror("Критическая ошибка",
                             f"Произошла критическая ошибка при запуске приложения: {str(e)}\n\n"
                             f"Пожалуйста, перезапустите приложение.")


if __name__ == "__main__":
    main()