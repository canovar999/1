"""
Модуль для выполнения действий в покерных приложениях.
Включает человекоподобные задержки и поиск окон PPPoker.
"""

import time
import random
import logging
from typing import Dict, Tuple, Optional, List

logger = logging.getLogger(__name__)

try:
    import pyautogui
    import cv2
    import numpy as np
    from PIL import ImageGrab
    import win32gui
    import win32con
    
    # Отключаем fail-safe pyautogui (можем двигать мышь в углы)
    pyautogui.FAILSAFE = False
    DEPENDENCIES_OK = True
except ImportError as e:
    logger.warning(f"Windows dependencies not available: {e}")
    DEPENDENCIES_OK = False


class HumanBehaviorSimulator:
    """Симулирует человеческое поведение при взаимодействии с интерфейсом."""
    
    @staticmethod
    def human_delay(min_delay: float = 0.5, max_delay: float = 2.0) -> None:
        """Человеческая задержка между действиями."""
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
    
    @staticmethod
    def thinking_delay() -> None:
        """Задержка на 'размышление' перед важным решением."""
        delay = random.uniform(1.5, 4.0)
        time.sleep(delay)
    
    @staticmethod
    def mouse_movement_delay() -> None:
        """Короткая задержка при движении мыши."""
        delay = random.uniform(0.1, 0.3)
        time.sleep(delay)
    
    @staticmethod
    def human_mouse_move(x: int, y: int) -> None:
        """Человекоподобное движение мыши к цели."""
        if not DEPENDENCIES_OK:
            logger.warning("Cannot execute mouse movement - dependencies missing")
            return
            
        current_x, current_y = pyautogui.position()
        
        # Добавляем небольшую случайность к целевой точке
        target_x = x + random.randint(-3, 3)
        target_y = y + random.randint(-3, 3)
        
        # Вычисляем расстояние
        distance = ((target_x - current_x) ** 2 + (target_y - current_y) ** 2) ** 0.5
        
        # Время движения зависит от расстояния
        duration = min(0.5 + distance / 1000, 1.5)
        
        # Плавное движение с небольшой случайностью в траектории
        pyautogui.moveTo(target_x, target_y, duration=duration, tween=pyautogui.easeInOutQuad)
        
        # Короткая пауза после движения
        HumanBehaviorSimulator.mouse_movement_delay()
    
    @staticmethod
    def human_click(x: int, y: int, button: str = 'left') -> None:
        """Человекоподобный клик."""
        if not DEPENDENCIES_OK:
            logger.warning("Cannot execute click - dependencies missing")
            return
            
        HumanBehaviorSimulator.human_mouse_move(x, y)
        
        # Небольшая пауза перед кликом
        time.sleep(random.uniform(0.05, 0.15))
        
        # Клик с небольшой случайностью в длительности
        click_duration = random.uniform(0.05, 0.12)
        pyautogui.mouseDown(button=button)
        time.sleep(click_duration)
        pyautogui.mouseUp(button=button)
        
        # Пауза после клика
        HumanBehaviorSimulator.human_delay(0.2, 0.5)


class PPPokerWindowDetector:
    """Детектор окон PPPoker на экране."""
    
    def __init__(self):
        self.pppoker_windows = []
        self.window_title_patterns = ['PPPoker', 'pppoker']
    
    def find_pppoker_windows(self) -> List[Dict]:
        """Находит все открытые окна PPPoker."""
        self.pppoker_windows = []
        
        if not DEPENDENCIES_OK:
            logger.warning("Cannot find windows - dependencies missing")
            return []
        
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                
                # Проверяем, содержит ли заголовок PPPoker
                for pattern in self.window_title_patterns:
                    if pattern.lower() in window_text.lower():
                        rect = win32gui.GetWindowRect(hwnd)
                        window_info = {
                            'hwnd': hwnd,
                            'title': window_text,
                            'rect': rect,
                            'x': rect[0],
                            'y': rect[1],
                            'width': rect[2] - rect[0],
                            'height': rect[3] - rect[1]
                        }
                        windows.append(window_info)
                        break
            return True
        
        win32gui.EnumWindows(enum_windows_callback, self.pppoker_windows)
        
        logger.info(f"Найдено {len(self.pppoker_windows)} окон PPPoker")
        return self.pppoker_windows
    
    def capture_window(self, window_info: Dict) -> Optional[np.ndarray]:
        """Захватывает скриншот окна PPPoker."""
        if not DEPENDENCIES_OK:
            logger.warning("Cannot capture window - dependencies missing")
            return None
            
        try:
            # Активируем окно
            win32gui.SetForegroundWindow(window_info['hwnd'])
            time.sleep(0.1)
            
            # Делаем скриншот области окна
            x, y = window_info['x'], window_info['y']
            width, height = window_info['width'], window_info['height']
            
            screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))
            
            # Конвертируем в OpenCV формат
            opencv_image = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
            return opencv_image
            
        except Exception as e:
            logger.error(f"Ошибка захвата окна: {e}")
            return None
    
    def get_active_table(self) -> Optional[Dict]:
        """Получает активный стол PPPoker."""
        windows = self.find_pppoker_windows()
        
        if not windows:
            return None
        
        # Возвращаем первое найденное окно
        # В будущем можно добавить логику выбора активного стола
        return windows[0]


class ActionExecutor:
    """Исполнитель действий в покерных приложениях."""
    
    def __init__(self):
        self.window_detector = PPPokerWindowDetector()
        self.behavior_sim = HumanBehaviorSimulator()
        self.last_action_time = 0
        
        # Настройки безопасности
        self.min_action_interval = 1.0  # Минимальный интервал между действиями
        self.max_actions_per_minute = 30  # Максимум действий в минуту
        
        self.action_history = []  # История действий для анализа
    
    def execute_action(self, action: str, amount: Optional[float] = None) -> bool:
        """
        Выполняет действие в покерном приложении.
        
        Args:
            action: Тип действия ('fold', 'call', 'check', 'raise')
            amount: Размер ставки (для raise)
            
        Returns:
            True если действие выполнено успешно
        """
        try:
            if not DEPENDENCIES_OK:
                logger.warning("Cannot execute action - dependencies missing")
                return False
                
            # Проверяем безопасность (не слишком ли часто делаем действия)
            if not self._is_action_safe():
                logger.warning("Действие заблокировано из-за ограничений безопасности")
                return False
            
            # Находим активное окно PPPoker
            active_window = self.window_detector.get_active_table()
            if not active_window:
                logger.error("Не найдено активное окно PPPoker")
                return False
            
            # Захватываем скриншот
            screenshot = self.window_detector.capture_window(active_window)
            if screenshot is None:
                logger.error("Не удалось сделать скриншот")
                return False
            
            # Ищем кнопки действий
            from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
            processor = PPPokerImageProcessor()
            buttons = processor.detect_action_buttons(screenshot)
            
            if not buttons:
                logger.error("Не найдены кнопки действий")
                return False
            
            # Выполняем действие
            success = self._perform_action(action, buttons, active_window, amount)
            
            # Записываем в историю
            self.action_history.append({
                'action': action,
                'amount': amount,
                'timestamp': time.time(),
                'success': success
            })
            
            # Обновляем время последнего действия
            self.last_action_time = time.time()
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка выполнения действия {action}: {e}")
            return False
    
    def _is_action_safe(self) -> bool:
        """Проверяет, безопасно ли выполнять действие сейчас."""
        current_time = time.time()
        
        # Проверяем минимальный интервал
        if current_time - self.last_action_time < self.min_action_interval:
            return False
        
        # Проверяем количество действий за последнюю минуту
        recent_actions = [
            action for action in self.action_history
            if current_time - action['timestamp'] < 60
        ]
        
        if len(recent_actions) >= self.max_actions_per_minute:
            return False
        
        return True
    
    def _perform_action(self, action: str, buttons: Dict[str, Tuple[int, int]], 
                      window_info: Dict, amount: Optional[float] = None) -> bool:
        """Выполняет конкретное действие."""
        
        # Добавляем задержку на "размышление" для важных решений
        if action in ['raise', 'call']:
            self.behavior_sim.thinking_delay()
        else:
            self.behavior_sim.human_delay()
        
        # Получаем координаты кнопки
        if action not in buttons:
            logger.error(f"Кнопка {action} не найдена")
            return False
        
        button_x, button_y = buttons[action]
        
        # Конвертируем локальные координаты в глобальные
        global_x = window_info['x'] + button_x
        global_y = window_info['y'] + button_y
        
        logger.info(f"Выполняем действие {action} в координатах ({global_x}, {global_y})")
        
        # Выполняем клик
        self.behavior_sim.human_click(global_x, global_y)
        
        # Если это raise, нужно ввести сумму
        if action == 'raise' and amount:
            return self._handle_raise_amount(amount)
        
        return True
    
    def _handle_raise_amount(self, amount: float) -> bool:
        """Обрабатывает ввод суммы для raise."""
        if not DEPENDENCIES_OK:
            logger.warning("Cannot handle raise amount - dependencies missing")
            return False
            
        try:
            # Ждем появления поля ввода
            time.sleep(0.5)
            
            # Очищаем поле (Ctrl+A, Delete)
            pyautogui.keyDown('ctrl')
            pyautogui.press('a')
            pyautogui.keyUp('ctrl')
            time.sleep(0.1)
            pyautogui.press('delete')
            time.sleep(0.2)
            
            # Вводим сумму
            amount_str = str(int(amount))  # Целое число BB
            
            for char in amount_str:
                pyautogui.press(char)
                time.sleep(random.uniform(0.05, 0.15))  # Человеческая скорость печати
            
            # Подтверждаем ввод
            time.sleep(0.3)
            pyautogui.press('enter')
            
            logger.info(f"Введена сумма raise: {amount} BB")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка ввода суммы raise: {e}")
            return False
    
    def get_action_history(self) -> List[Dict]:
        """Возвращает историю действий."""
        return self.action_history.copy()
    
    def clear_history(self) -> None:
        """Очищает историю действий."""
        self.action_history.clear()
    
    def test_button_detection(self) -> Dict:
        """Тестирует детекцию кнопок на текущем экране."""
        try:
            if not DEPENDENCIES_OK:
                return {'error': 'Dependencies missing'}
                
            active_window = self.window_detector.get_active_table()
            if not active_window:
                return {'error': 'PPPoker window not found'}
            
            screenshot = self.window_detector.capture_window(active_window)
            if screenshot is None:
                return {'error': 'Failed to capture screenshot'}
            
            from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor
            processor = PPPokerImageProcessor()
            
            buttons = processor.detect_action_buttons(screenshot)
            cards = processor.find_my_cards(screenshot)
            pot = processor.detect_pot_amount(screenshot)
            
            return {
                'window': active_window,
                'buttons': buttons,
                'my_cards': [str(card) for card in cards],
                'pot': pot
            }
            
        except Exception as e:
            return {'error': str(e)}