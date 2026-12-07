# -*- coding: utf-8 -*-
# "Сто к одному" — игра для Android (Kivy)
# Запуск на ПК: pip install kivy, затем python main.py
# Сборка APK — см. README.md

import random

from kivy.app import App
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from questions import QUESTIONS

QUESTIONS_PER_TIMED_GAME = 5
QUESTIONS_PER_POINTS_GAME = 20
TIMER_SECONDS = 20
MAX_PLAYERS = 6


def points_for(count):
    """Очки за ответы по популярности: топ-1 — 40, дальше вниз."""
    base = [40, 25, 15, 10, 7, 4]
    if count <= len(base):
        return base[:count]
    return base + [2] * (count - len(base))


class Deck:
    """Выдаёт вопросы без повторов, пока банк не кончится, затем тасует заново."""

    def __init__(self):
        self.cards = []

    def draw(self, n):
        while len(self.cards) < n:
            full = list(QUESTIONS)
            random.shuffle(full)
            self.cards += full
        taken = self.cards[:n]
        self.cards = self.cards[n:]
        return taken


def wrap_label(text, size=24, halign='center', bold=False, **kw):
    """Метка с переносом строк и высотой по содержимому — текст не наезжает друг на друга."""
    lbl = Label(text=text, font_size=dp(size), halign=halign, valign='middle',
                size_hint_y=None, bold=bold)
    lbl.bind(width=lambda inst, w: setattr(inst, 'text_size', (w, None)))
    lbl.bind(texture_size=lambda inst, t: setattr(inst, 'height', t[1] + dp(6)))
    for k, v in kw.items():
        setattr(lbl, k, v)
    return lbl


def answers_block(answers):
    """Блок ответов с очками — как во вскрытии финала «Сто к одному»."""
    pts = points_for(len(answers))
    box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(4))
    box.bind(minimum_height=box.setter('height'))
    for a, p in zip(answers, pts):
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        row.add_widget(wrap_label(str(p), 19, halign='right',
                                  color=(1, 0.55, 0.1, 1), bold=True))
        row.add_widget(wrap_label(a, 19, halign='left'))
        box.add_widget(row)
    scroll = ScrollView()
    scroll.add_widget(box)
    return scroll


class MenuScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(**kw)
        layout = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(16))
        layout.add_widget(Widget())
        layout.add_widget(wrap_label('СТО К ОДНОМУ', 44,
                                     size_hint_y=None, height=dp(80), bold=True))
        layout.add_widget(wrap_label('Выберите режим игры', 20,
                                     size_hint_y=None, height=dp(40)))
        layout.add_widget(Button(
            text='Играть на время', font_size=dp(22),
            size_hint_y=None, height=dp(70),
            on_press=lambda *a: app.open_setup()))
        layout.add_widget(Button(
            text='Играть на очки', font_size=dp(22),
            size_hint_y=None, height=dp(70),
            on_press=lambda *a: app.open_points()))
        layout.add_widget(Widget())
        self.add_widget(layout)


class SetupScreen(Screen):
    """Экран добавления игроков для режима на время."""

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.rows = []  # TextInput каждого игрока

        layout = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))

        layout.add_widget(wrap_label('Игроки (до 6)', 28,
                                     size_hint_y=None, height=dp(44), bold=True))

        # Список игроков — сверху вниз
        self.list_box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(6))
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView()
        scroll.add_widget(self.list_box)
        layout.add_widget(scroll)

        # Нижняя панель добавления
        self.bottom = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        self.name_input = TextInput(
            multiline=False, font_size=dp(16),
            hint_text='Введите имя игрока', write_tab=False)
        self.add_btn = Button(text='Добавить игрока', font_size=dp(15), on_press=self.add_player)
        self.bottom.add_widget(self.name_input)
        self.bottom.add_widget(self.add_btn)
        layout.add_widget(self.bottom)

        # Кнопка «Играть» появляется после добавления первого игрока
        self.play_btn = Button(
            text='Играть', font_size=dp(24),
            size_hint_y=None, height=dp(64), on_press=self.start_game)
        self.play_btn.disabled = True
        layout.add_widget(self.play_btn)

        layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44),
            on_press=lambda *a: self.app.open_menu()))
        self.add_widget(layout)

    def add_player(self, *a):
        if len(self.rows) >= MAX_PLAYERS:
            return
        idx = len(self.rows) + 1
        ti = TextInput(multiline=False, font_size=dp(16),
                       hint_text='Имя игрока ' + str(idx), write_tab=False)
        del_btn = Button(text='X', size_hint_x=None, width=dp(48), font_size=dp(18),
                         on_press=lambda inst, r=ti: self.remove_player(r))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(ti)
        row.add_widget(del_btn)
        self.list_box.add_widget(row)
        self.rows.append(ti)
        self.play_btn.disabled = False
        if len(self.rows) >= MAX_PLAYERS:
            self.bottom.opacity = 0
            self.bottom.disabled = True

    def remove_player(self, ti):
        if ti not in self.rows:
            return
        self.rows.remove(ti)
        for row in list(self.list_box.children):
            if row.children[0] is ti:
                self.list_box.remove_widget(row)
                break
        self.play_btn.disabled = len(self.rows) == 0
        if len(self.rows) < MAX_PLAYERS:
            self.bottom.opacity = 1
            self.bottom.disabled = False

    def start_game(self, *a):
        if not self.rows:
            return
        names = []
        for i, ti in enumerate(self.rows, 1):
            name = ti.text.strip()
            names.append(name if name else 'Игрок ' + str(i))
        self.app.start_timed_game(names)


class TimedGameScreen(Screen):
    """Режим на время.

    20 секунд таймер, вопросы показываются по одному.
    Нажали «Дальше» — вопрос считается пройденным, показывается следующий.
    Время вышло — вскрываются ответы только на пройденные вопросы.
    """

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.event = None
        self.layout = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        self.add_widget(self.layout)
        self.show_start()

    def clear(self):
        if self.event:
            self.event.cancel()
            self.event = None
        self.layout.clear_widgets()

    def open(self):
        self.show_start()

    def show_start(self, *a):
        self.clear()
        if self.app.players:
            self.layout.add_widget(wrap_label(
                'Играют: ' + ', '.join(self.app.players), 15,
                size_hint_y=None, height=dp(30)))
        self.layout.add_widget(Widget())
        self.layout.add_widget(wrap_label(
            '20 секунд на вопросы.\n\nВопросы идут по одному.\nНажали «Дальше» — вопрос пройден,\nпоявляется следующий.\n\nОтветы откроются только на те\nвопросы, которые вы успели пройти.', 20))
        self.layout.add_widget(Widget())
        self.layout.add_widget(Button(
            text='Начать', font_size=dp(26),
            size_hint_y=None, height=dp(72), on_press=self.begin_round))
        self.layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44), on_press=self.back_to_menu))

    def begin_round(self, *a):
        self.questions = self.app.deck.draw(QUESTIONS_PER_TIMED_GAME)
        self.seconds = TIMER_SECONDS
        self.q_index = 0   # какой вопрос сейчас на экране
        self.passed = 0    # сколько вопросов пройдено кнопкой «Дальше»
        self.layout.clear_widgets()
        self.show_question()
        self.event = Clock.schedule_interval(self.tick, 1)

    def show_question(self):
        """Таймер сверху, вопрос по центру, снизу кнопка «Дальше»."""
        self.timer_label = wrap_label(str(self.seconds), 60,
                                      size_hint_y=None, height=dp(80), bold=True,
                                      color=(1, 0.35, 0.1, 1))
        self.layout.add_widget(self.timer_label)
        self.layout.add_widget(wrap_label(
            'Вопрос ' + str(self.q_index + 1) + ' из ' + str(QUESTIONS_PER_TIMED_GAME), 16,
            size_hint_y=None, height=dp(28)))
        self.layout.add_widget(Widget())
        q, _ = self.questions[self.q_index]
        self.layout.add_widget(wrap_label(q, 28, bold=True))
        self.layout.add_widget(Widget())
        btn_text = ('Дальше' if self.q_index + 1 < QUESTIONS_PER_TIMED_GAME
                    else 'Показать ответы')
        self.layout.add_widget(Button(
            text=btn_text, font_size=dp(22),
            size_hint_y=None, height=dp(70), on_press=self.next_question))

    def next_question(self, *a):
        if not self.event:
            # время уже вышло — нажимать «Дальше» бессмысленно
            return
        self.passed += 1
        if self.q_index + 1 >= QUESTIONS_PER_TIMED_GAME:
            # все вопросы пройдены — сразу к вскрытию ответов
            if self.event:
                self.event.cancel()
                self.event = None
            self.show_reveal(0)
        else:
            self.q_index += 1
            self.layout.clear_widgets()
            self.show_question()

    def tick(self, dt):
        self.seconds -= 1
        if self.seconds <= 0:
            if self.event:
                self.event.cancel()
                self.event = None
            if self.passed == 0:
                self.show_time_up()
            else:
                self.show_reveal(0)
        else:
            self.timer_label.text = str(self.seconds)

    def show_time_up(self):
        self.layout.clear_widgets()
        self.layout.add_widget(Widget())
        self.layout.add_widget(wrap_label(
            'Время вышло!\n\nНи один вопрос не пройден —\nответы вскрывать нечего.', 24,
            bold=True))
        self.layout.add_widget(Widget())
        self.layout.add_widget(Button(
            text='Ещё игра', font_size=dp(24),
            size_hint_y=None, height=dp(70), on_press=self.show_start))
        self.layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44), on_press=self.back_to_menu))

    def show_reveal(self, idx):
        """Вскрытие: вопрос, ответы и очки, кнопка «Дальше»."""
        self.clear()
        passed_q = self.questions[:self.passed]
        q, answers = passed_q[idx]
        self.layout.add_widget(wrap_label(
            'Вопрос ' + str(idx + 1) + ' из ' + str(len(passed_q)), 15,
            size_hint_y=None, height=dp(26)))
        self.layout.add_widget(wrap_label(q, 23, bold=True))
        self.layout.add_widget(answers_block(answers))
        if idx + 1 < len(passed_q):
            self.layout.add_widget(Button(
                text='Дальше', font_size=dp(22),
                size_hint_y=None, height=dp(64),
                on_press=lambda *a, i=idx + 1: self.show_reveal(i)))
        else:
            self.layout.add_widget(Button(
                text='Итоги игры', font_size=dp(22),
                size_hint_y=None, height=dp(64), on_press=self.show_start))
        self.layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44), on_press=self.back_to_menu))

    def back_to_menu(self, *a):
        self.clear()
        self.app.open_menu()


class PointsGameScreen(Screen):
    """Режим на очки: 20 вопросов — вопрос, «Дальше», ответы с очками."""

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.layout = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        self.add_widget(self.layout)
        self.show_start()

    def clear(self):
        self.layout.clear_widgets()

    def open(self):
        self.show_start()

    def show_start(self, *a):
        self.clear()
        self.layout.add_widget(Widget())
        self.layout.add_widget(wrap_label(
            '20 вопросов.\n\nЧитайте вопрос и нажмите «Дальше» —\nоткроются ответы и очки.', 22))
        self.layout.add_widget(Widget())
        self.layout.add_widget(Button(
            text='Начать', font_size=dp(26),
            size_hint_y=None, height=dp(72), on_press=self.begin_round))
        self.layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44), on_press=self.back_to_menu))

    def begin_round(self, *a):
        self.questions = self.app.deck.draw(QUESTIONS_PER_POINTS_GAME)
        self.q_index = 0
        self.show_question()

    def show_question(self):
        self.clear()
        self.layout.add_widget(wrap_label(
            'Вопрос ' + str(self.q_index + 1) + ' из ' + str(QUESTIONS_PER_POINTS_GAME), 15,
            size_hint_y=None, height=dp(26)))
        self.layout.add_widget(Widget())
        q, _ = self.questions[self.q_index]
        self.layout.add_widget(wrap_label(q, 28, bold=True))
        self.layout.add_widget(Widget())
        self.layout.add_widget(Button(
            text='Дальше', font_size=dp(22),
            size_hint_y=None, height=dp(70), on_press=self.show_answers))

    def show_answers(self, *a):
        q, answers = self.questions[self.q_index]
        last = self.q_index + 1 >= QUESTIONS_PER_POINTS_GAME
        self.clear()
        self.layout.add_widget(wrap_label(q, 22, bold=True))
        self.layout.add_widget(answers_block(answers))
        if not last:
            self.layout.add_widget(Button(
                text='Дальше', font_size=dp(22),
                size_hint_y=None, height=dp(70), on_press=self.next_question))
        else:
            self.layout.add_widget(Button(
                text='Итоги игры', font_size=dp(22),
                size_hint_y=None, height=dp(70), on_press=self.show_start))
        self.layout.add_widget(Button(
            text='В меню', font_size=dp(16),
            size_hint_y=None, height=dp(44), on_press=self.back_to_menu))

    def next_question(self, *a):
        self.q_index += 1
        self.show_question()

    def back_to_menu(self, *a):
        self.clear()
        self.app.open_menu()


class GameApp(App):
    def build(self):
        Window.softinput_mode = 'below_target'
        self.deck = Deck()
        self.players = []
        sm = ScreenManager()
        self.menu_screen = MenuScreen(self, name='menu')
        self.setup_screen = SetupScreen(self, name='setup')
        self.timed_screen = TimedGameScreen(self, name='timed')
        self.points_screen = PointsGameScreen(self, name='points')
        for s in (self.menu_screen, self.setup_screen,
                  self.timed_screen, self.points_screen):
            sm.add_widget(s)
        return sm

    def open_menu(self):
        self.root.current = 'menu'

    def open_setup(self):
        self.root.current = 'setup'

    def start_timed_game(self, names):
        self.players = names
        self.root.current = 'timed'
        self.timed_screen.open()

    def open_points(self):
        self.root.current = 'points'
        self.points_screen.open()


if __name__ == '__main__':
    GameApp().run()
