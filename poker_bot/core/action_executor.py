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
        """Задержка на "размышление" перед важным решением."""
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
        
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_text = win32gui.GetWindowText(hwnd)
                
                # Проверяем, содержит ли заголовок PPPoker
                for pattern in self.window_title_patterns:
                    if pattern.lower() in window_text.lower():
                        rect = win32gui.GetWindowRect(hwnd)
                        window_info = {\n                            'hwnd': hwnd,\n                            'title': window_text,\n                            'rect': rect,\n                            'x': rect[0],\n                            'y': rect[1],\n                            'width': rect[2] - rect[0],\n                            'height': rect[3] - rect[1]\n                        }\n                        windows.append(window_info)\n                        break\n            return True\n        \n        win32gui.EnumWindows(enum_windows_callback, self.pppoker_windows)\n        \n        logger.info(f\"Найдено {len(self.pppoker_windows)} окон PPPoker\")\n        return self.pppoker_windows\n    \n    def capture_window(self, window_info: Dict) -> Optional[np.ndarray]:\n        \"\"\"Захватывает скриншот окна PPPoker.\"\"\"\n        try:\n            # Активируем окно\n            win32gui.SetForegroundWindow(window_info['hwnd'])\n            time.sleep(0.1)\n            \n            # Делаем скриншот области окна\n            x, y = window_info['x'], window_info['y']\n            width, height = window_info['width'], window_info['height']\n            \n            screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))\n            \n            # Конвертируем в OpenCV формат\n            opencv_image = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)\n            \n            return opencv_image\n            \n        except Exception as e:\n            logger.error(f\"Ошибка захвата окна: {e}\")\n            return None\n    \n    def get_active_table(self) -> Optional[Dict]:\n        \"\"\"Получает активный стол PPPoker.\"\"\"\n        windows = self.find_pppoker_windows()\n        \n        if not windows:\n            return None\n        \n        # Возвращаем первое найденное окно\n        # В будущем можно добавить логику выбора активного стола\n        return windows[0]


class ActionExecutor:\n    \"\"\"Исполнитель действий в покерных приложениях.\"\"\"\n    \n    def __init__(self):\n        self.window_detector = PPPokerWindowDetector()\n        self.behavior_sim = HumanBehaviorSimulator()\n        self.last_action_time = 0\n        \n        # Настройки безопасности\n        self.min_action_interval = 1.0  # Минимальный интервал между действиями\n        self.max_actions_per_minute = 30  # Максимум действий в минуту\n        \n        self.action_history = []  # История действий для анализа\n    \n    def execute_action(self, action: str, amount: Optional[float] = None) -> bool:\n        \"\"\"\n        Выполняет действие в покерном приложении.\n        \n        Args:\n            action: Тип действия ('fold', 'call', 'check', 'raise')\n            amount: Размер ставки (для raise)\n            \n        Returns:\n            True если действие выполнено успешно\n        \"\"\"\n        try:\n            # Проверяем безопасность (не слишком ли часто делаем действия)\n            if not self._is_action_safe():\n                logger.warning(\"Действие заблокировано из-за ограничений безопасности\")\n                return False\n            \n            # Находим активное окно PPPoker\n            active_window = self.window_detector.get_active_table()\n            if not active_window:\n                logger.error(\"Не найдено активное окно PPPoker\")\n                return False\n            \n            # Захватываем скриншот\n            screenshot = self.window_detector.capture_window(active_window)\n            if screenshot is None:\n                logger.error(\"Не удалось сделать скриншот\")\n                return False\n            \n            # Ищем кнопки действий\n            from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor\n            processor = PPPokerImageProcessor()\n            buttons = processor.detect_action_buttons(screenshot)\n            \n            if not buttons:\n                logger.error(\"Не найдены кнопки действий\")\n                return False\n            \n            # Выполняем действие\n            success = self._perform_action(action, buttons, active_window, amount)\n            \n            # Записываем в историю\n            self.action_history.append({\n                'action': action,\n                'amount': amount,\n                'timestamp': time.time(),\n                'success': success\n            })\n            \n            # Обновляем время последнего действия\n            self.last_action_time = time.time()\n            \n            return success\n            \n        except Exception as e:\n            logger.error(f\"Ошибка выполнения действия {action}: {e}\")\n            return False\n    \n    def _is_action_safe(self) -> bool:\n        \"\"\"Проверяет, безопасно ли выполнять действие сейчас.\"\"\"\n        current_time = time.time()\n        \n        # Проверяем минимальный интервал\n        if current_time - self.last_action_time < self.min_action_interval:\n            return False\n        \n        # Проверяем количество действий за последнюю минуту\n        recent_actions = [\n            action for action in self.action_history\n            if current_time - action['timestamp'] < 60\n        ]\n        \n        if len(recent_actions) >= self.max_actions_per_minute:\n            return False\n        \n        return True\n    \n    def _perform_action(self, action: str, buttons: Dict[str, Tuple[int, int]], \n                      window_info: Dict, amount: Optional[float] = None) -> bool:\n        \"\"\"Выполняет конкретное действие.\"\"\"\n        \n        # Добавляем задержку на \"размышление\" для важных решений\n        if action in ['raise', 'call']:\n            self.behavior_sim.thinking_delay()\n        else:\n            self.behavior_sim.human_delay()\n        \n        # Получаем координаты кнопки\n        if action not in buttons:\n            logger.error(f\"Кнопка {action} не найдена\")\n            return False\n        \n        button_x, button_y = buttons[action]\n        \n        # Конвертируем локальные координаты в глобальные\n        global_x = window_info['x'] + button_x\n        global_y = window_info['y'] + button_y\n        \n        logger.info(f\"Выполняем действие {action} в координатах ({global_x}, {global_y})\")\n        \n        # Выполняем клик\n        self.behavior_sim.human_click(global_x, global_y)\n        \n        # Если это raise, нужно ввести сумму\n        if action == 'raise' and amount:\n            return self._handle_raise_amount(amount)\n        \n        return True\n    \n    def _handle_raise_amount(self, amount: float) -> bool:\n        \"\"\"Обрабатывает ввод суммы для raise.\"\"\"\n        try:\n            # Ждем появления поля ввода\n            time.sleep(0.5)\n            \n            # Очищаем поле (Ctrl+A, Delete)\n            pyautogui.keyDown('ctrl')\n            pyautogui.press('a')\n            pyautogui.keyUp('ctrl')\n            time.sleep(0.1)\n            pyautogui.press('delete')\n            time.sleep(0.2)\n            \n            # Вводим сумму\n            amount_str = str(int(amount))  # Целое число BB\n            \n            for char in amount_str:\n                pyautogui.press(char)\n                time.sleep(random.uniform(0.05, 0.15))  # Человеческая скорость печати\n            \n            # Подтверждаем ввод\n            time.sleep(0.3)\n            pyautogui.press('enter')\n            \n            logger.info(f\"Введена сумма raise: {amount} BB\")\n            return True\n            \n        except Exception as e:\n            logger.error(f\"Ошибка ввода суммы raise: {e}\")\n            return False\n    \n    def get_action_history(self) -> List[Dict]:\n        \"\"\"Возвращает историю действий.\"\"\"\n        return self.action_history.copy()\n    \n    def clear_history(self) -> None:\n        \"\"\"Очищает историю действий.\"\"\"\n        self.action_history.clear()\n    \n    def test_button_detection(self) -> Dict:\n        \"\"\"Тестирует детекцию кнопок на текущем экране.\"\"\"\n        try:\n            active_window = self.window_detector.get_active_table()\n            if not active_window:\n                return {'error': 'PPPoker window not found'}\n            \n            screenshot = self.window_detector.capture_window(active_window)\n            if screenshot is None:\n                return {'error': 'Failed to capture screenshot'}\n            \n            from poker_bot.vision.image_processing_fixed import PPPokerImageProcessor\n            processor = PPPokerImageProcessor()\n            \n            buttons = processor.detect_action_buttons(screenshot)\n            cards = processor.find_my_cards(screenshot)\n            pot = processor.detect_pot_amount(screenshot)\n            \n            return {\n                'window': active_window,\n                'buttons': buttons,\n                'my_cards': [str(card) for card in cards],\n                'pot': pot\n            }\n            \n        except Exception as e:\n            return {'error': str(e)}