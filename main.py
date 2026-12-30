from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog, MDDialogHeadlineText, MDDialogContentContainer, MDDialogIcon, MDDialogButtonContainer
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.slider import MDSlider, MDSliderHandle, MDSliderValueLabel
from kivymd.utils.set_bars_colors import set_bars_colors
from kivymd.uix.card import MDCard

from kivy.lang import Builder
from kivy.clock import Clock
from kivy.utils import platform
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.uix.widget import Widget
from kivy.properties import NumericProperty, ListProperty
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.metrics import dp
from kivy.animation import Animation
from kivy.storage.jsonstore import JsonStore

import os
from decimal import Decimal, ROUND_HALF_UP



class GradeScale(Widget):
    score = NumericProperty(2.0)
    track_color = ListProperty([0.5, 0.5, 0.5, 0.25])
    accent_color = ListProperty([0.2, 0.7, 0.3, 1.0])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            self._bg_color = Color(*self.track_color)
            self._bg_rect = RoundedRectangle()

            self._tick_colors = []
            self._tick_lines = []
            for _ in range(4):
                self._tick_colors.append(Color(*self.track_color))
                self._tick_lines.append(Line(width=dp(1.5)))

            self._fill_color = Color(*self.accent_color)
            self._fill_rect = RoundedRectangle()
            self._knob = Ellipse()

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            score=self._redraw,
            track_color=self._redraw,
            accent_color=self._redraw,
        )

    def _redraw(self, *args):
        if self.width <= 0 or self.height <= 0:
            return

        clamped = max(2.0, min(5.0, float(self.score)))
        progress = (clamped - 2.0) / 3.0

        cy = self.center_y
        line_h = dp(4)
        tick_h = dp(12)
        knob_r = dp(7)
        fill_w = self.width * progress

        self._bg_color.rgba = self.track_color
        self._bg_rect.pos = (self.x, cy - line_h / 2)
        self._bg_rect.size = (self.width, line_h)
        self._bg_rect.radius = [line_h / 2]

        for i in range(4):
            tx = self.x + self.width * (i / 3.0)
            self._tick_colors[i].rgba = self.accent_color if (i / 3.0) <= progress else self.track_color
            self._tick_lines[i].points = [tx, cy - tick_h / 2, tx, cy + tick_h / 2]

        self._fill_color.rgba = self.accent_color
        self._fill_rect.pos = (self.x, cy - line_h / 2)
        self._fill_rect.size = (fill_w, line_h)
        self._fill_rect.radius = [line_h / 2]

        kx = self.x + fill_w
        self._knob.pos = (kx - knob_r, cy - knob_r)
        self._knob.size = (knob_r * 2, knob_r * 2)

class StaticMDCard(MDCard):
    def on_press(self, *args):
        pass

    def on_release(self, *args):
        pass

class EduCalcApp(MDApp):

    def get_safe_storage_dir(self):
        if platform == 'android':
            path = self.user_data_dir
        else:
            # На Linux/macOS берём XDG_CONFIG_HOME или ~/.config, на Windows — AppData
            base_dir = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
            if platform == 'win':
                base_dir = os.environ.get('APPDATA') or os.path.expanduser('~')
            path = os.path.join(base_dir, 'educalc')

        try:
            os.makedirs(path, exist_ok=True)
            return path
        except OSError:
            # Аварийный фолбэк в папку рядом с main.py, если прав на запись в систему нет
            fallback = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
            os.makedirs(fallback, exist_ok=True)
            return fallback

    def on_start(self):
        # Привязываем автоматическое обновление баров при любом изменении цвета фона
        self.theme_cls.bind(backgroundColor=self.update_system_bars)
        self.theme_cls.bind(theme_style=self.update_system_bars)
        # Вызываем с небольшой задержкой при старте, чтобы окно Android успело инициализироваться
        Clock.schedule_once(self.update_system_bars, 0.1)

    def update_system_bars(self, *args):
        bg_color = self.theme_cls.backgroundColor  # Текущий цвет фона (RGBA)
        # Если тема тёмная — иконки часов и батареи делаем светлыми ("Light"), и наоборот
        icons = "Light" if self.theme_cls.theme_style == "Dark" else "Dark"

        set_bars_colors(
            bg_color,  # Цвет верхнего статус-бара
            bg_color,  # Цвет нижней панели жестов
            icons,     # Цвет системных иконок ("Light" или "Dark")
        )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Создаст settings.json в безопасной директории на любой ОС
        store_path = os.path.join(self.get_safe_storage_dir(), 'settings.json')
        self.store = JsonStore(store_path)

        # Загружаем сохранённое или берём значения по умолчанию
        if self.store.exists('settings'):
            data = self.store.get('settings')
            self.saved_theme = data.get('theme', 'Light')
            self.threshold = data.get('threshold', 0.50)
        else:
            self.saved_theme = 'Light'
            self.threshold = 0.5

    def build(self):

        if platform not in ('android', 'ios'):
            # Стартовый размер окна
            Window.size = (int(dp(450)), int(dp(840)))
            # Минимальный порог, меньше которого окно не сожмётся
            Window.minimum_width = int(dp(400))
            Window.minimum_height = int(dp(740))

        LabelBase.register(
            name='GoogleSans',
            fn_regular='font_regular.ttf',
            fn_bold='font_bold.ttf',
        )

        for style in self.theme_cls.font_styles:
            for role in self.theme_cls.font_styles[style]:
                if self.theme_cls.font_styles[style][role].get('font-name') != 'Icons':
                    self.theme_cls.font_styles[style][role]['font-name'] = 'GoogleSans'

        self.root = Builder.load_file('interface.kv')
        self.theme_cls.theme_style = self.saved_theme
        self.theme_cls.primary_palette = 'Green'
        self.update_system_bars()

        self.score_items = []
        self.themes = {'2': 'Red', '3': 'Orange', '4': 'Yellow', '5': 'Green'}
        self.score_num = 0

        return self.root

    def animate_scale(self, target_score):
        # Если уже запланирован старт с прошлого быстрого тапа — отменяем его
        if hasattr(self, '_scale_anim_event') and self._scale_anim_event:
            self._scale_anim_event.cancel()

        def _start_anim(dt):
            scale = self.root.ids.grade_scale
            Animation.cancel_all(scale, 'score')
            Animation(score=target_score, duration=0.25, t='out_cubic').start(scale)

        # Запускаем строго в следующем кадре, когда кнопка и тема уже отрисовались
        self._scale_anim_event = Clock.schedule_once(_start_anim, 0)

    def math_round(self, x):
        base = int(x)
        frac = Decimal(str(x)) - base
        rounded = frac.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return base + 1 if rounded >= Decimal(str(self.threshold)) else base

    def save_settings(self):
        self.store.put(
            'settings',
            theme=self.theme_cls.theme_style,
            threshold=self.threshold,
        )

    def theme_changer(self):
        if self.theme_cls.theme_style == 'Dark':
            self.theme_cls.theme_style = 'Light'
        else:
            self.theme_cls.theme_style = 'Dark'

        self.update_system_bars()

        self.save_settings()



    def threshold_edit(self):
        self.value_label = MDSliderValueLabel(
            text=str(self.threshold),
        )

        self.slider = MDSlider(
            MDSliderHandle(),
            self.value_label,
            min=50,
            max=99,
            step=1,
            value=self.threshold*100,
            size_hint_y=None,
            height=dp(48)
        )
        self.slider.bind(value=self.on_threshold_change)

        self.threshold_text_dialog = MDDialogHeadlineText(text=f"Порог перехода на следущую оценку: {self.threshold}\nВыберите значение:")
        self.dialog = MDDialog(
            MDDialogIcon(icon="tune-variant"),
            self.threshold_text_dialog,
            MDDialogContentContainer(
                MDBoxLayout(
                    self.slider,
                    orientation="vertical",
                    adaptive_height=True,
                    padding=[0, dp(32), 0, 0],
                )
            ),
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="Закрыть"),
                    style="filled",
                    on_release=lambda x: self.dialog.dismiss(),
                ),
            ),
            size_hint_x=0.88,
            adaptive_height=True,
        )
        self.dialog.open()

        def apply_slider_style(dt):
            self.value_label.text = f"{self.threshold:.2f}"
            self.slider.track_inactive_color = self.theme_cls.outlineVariantColor
            self.slider.track_inactive_step_point_color = (0, 0, 0, 0)
            self.slider.track_active_step_point_color = (0, 0, 0, 0)

        Clock.schedule_once(apply_slider_style, 0)

    def on_threshold_change(self, instance, value):
        self.threshold = round(int(value) / 100, 2)
        self.save_settings()
        self.value_label.text = f"{self.threshold:.2f}"
        self.threshold_text_dialog.text = f"Порог перехода на следущую оценку: {self.threshold}\nВыберите значение:"
        if self.score_num != 0:
            self.itog = str(self.math_round(sum(self.score_items) / self.score_num))
            if self.theme_cls.primary_palette != self.themes[self.itog]:
                self.theme_cls.primary_palette = self.themes[self.itog]
                self.update_system_bars()
            self.root.ids['final_score'].text = f'Итоговая оценка: {self.itog}'


    def backspace(self):
        if self.root.ids['all_scores'].text == 'Все оценки: ':
            pass
        elif self.score_num > 1:
            self.root.ids['all_scores'].text = self.root.ids['all_scores'].text[:-3:]
            self.score_items.pop(-1)
            self.score_num -= 1
            sredn_arifm = round(sum(self.score_items) / self.score_num, 2)
            self.root.ids['average_score'].text = 'Средняя оценка: ' + str(sredn_arifm)
            self.animate_scale(sredn_arifm)
            self.itog = str(self.math_round(float(sum(self.score_items) / self.score_num)))
            if self.theme_cls.primary_palette != self.themes[self.itog]:
                self.theme_cls.primary_palette = self.themes[self.itog]
                self.update_system_bars()
            self.root.ids['final_score'].text = f'Итоговая оценка: {self.itog}'
        elif self.score_num == 1:
            self.theme_cls.primary_palette = 'Green'
            self.root.ids['final_score'].text = 'Итоговая оценка: '
            self.root.ids['average_score'].text = 'Средняя оценка: '
            self.animate_scale(2.0)
            self.root.ids['all_scores'].text = 'Все оценки: '
            self.score_items = []
            self.score_num = 0


    def clear_all(self):
        if self.theme_cls.primary_palette != 'Green':
            self.theme_cls.primary_palette = 'Green'
            self.update_system_bars()
        self.root.ids['final_score'].text = 'Итоговая оценка: '
        self.root.ids['average_score'].text = 'Средняя оценка: '
        self.animate_scale(2.0)
        self.root.ids['all_scores'].text = 'Все оценки: '
        self.score_items = []
        self.score_num = 0


    def adding_score(self, score):
        self.score_items.append(score)
        if self.score_num == 0:
            self.root.ids['all_scores'].text += str(score)
        else:
            self.root.ids['all_scores'].text += f', {str(score)}'
        self.score_num += 1
        sredn_arifm = round(sum(self.score_items) / self.score_num, 2)
        self.root.ids['average_score'].text = 'Средняя оценка: ' + str(sredn_arifm)
        self.animate_scale(sredn_arifm)
        self.itog = str(self.math_round(float(sum(self.score_items) / self.score_num)))
        if self.theme_cls.primary_palette != self.themes[self.itog]:
            self.theme_cls.primary_palette = self.themes[self.itog]
            self.update_system_bars()
        self.root.ids['final_score'].text = f'Итоговая оценка: {self.itog}'


    

EduCalcApp().run()
