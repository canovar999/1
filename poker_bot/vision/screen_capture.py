"""
Модуль для захвата экрана и определения игровых областей.
Поддерживает PPPoker и X-Poker.
"""

import cv2
import numpy as np
from PIL import Image, ImageGrab
import pyautogui
from screeninfo import get_monitors
from typing import Tuple, Optional, Dict, List
import time
import logging

logger = logging.getLogger(__name__)


class ScreenCapture:
    """Класс для захвата экрана и работы с игровыми областями."""
    
    def __init__(self):
        self.monitor_info = self._get_monitor_info()
        self.game_regions = {}
        self.last_screenshot = None
        self.screenshot_timestamp = 0
        
        # Отключаем fail-safe для pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
    
    def _get_monitor_info(self) -> Dict:
        """Получает информацию о мониторах."""
        monitors = get_monitors()
        return {
            'count': len(monitors),
            'primary': {
                'width': monitors[0].width,
                'height': monitors[0].height,
                'x': monitors[0].x,
                'y': monitors[0].y
            } if monitors else None,
            'all': monitors
        }
    
    def capture_screen(self, region: Optional[Tuple[int, int, int, int]] = None) -> np.ndarray:
        """
        Захватывает экран или его область.
        
        Args:
            region: Кортеж (x, y, width, height) для захвата области
            
        Returns:
            np.ndarray: Изображение в формате OpenCV (BGR)
        """
        try:
            if region:
                screenshot = ImageGrab.grab(bbox=region)
            else:
                screenshot = ImageGrab.grab()
            
            # Конвертируем PIL Image в OpenCV формат
            screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
            # Сохраняем последний скриншот
            self.last_screenshot = screenshot_cv
            self.screenshot_timestamp = time.time()
            
            return screenshot_cv
            
        except Exception as e:
            logger.error(f"Ошибка при захвате экрана: {e}")
            return np.array([])
    
    def detect_poker_app(self) -> Optional[Dict]:
        """
        Определяет активное покерное приложение и его границы.
        
        Returns:
            Dict с информацией о найденном приложении или None
        """
        screenshot = self.capture_screen()
        if screenshot.size == 0:
            return None
        
        # Шаблоны для поиска PPPoker и X-Poker
        app_templates = {
            'pppoker': self._detect_pppoker(screenshot),
            'xpoker': self._detect_xpoker(screenshot)
        }
        
        # Возвращаем первое найденное приложение
        for app_name, detection_result in app_templates.items():
            if detection_result:
                logger.info(f"Обнаружено приложение: {app_name}")
                return {
                    'name': app_name,
                    'region': detection_result['region'],
                    'confidence': detection_result.get('confidence', 0.0)
                }
        
        return None
    
    def _detect_pppoker(self, screenshot: np.ndarray) -> Optional[Dict]:
        """Определяет PPPoker на экране."""
        # Ищем характерные элементы PPPoker
        # Можно искать логотип, цвета интерфейса, кнопки и т.д.
        
        # Пример: поиск зеленого фона стола (характерный для покера)
        hsv = cv2.cvtColor(screenshot, cv2.COLOR_BGR2HSV)
        
        # Диапазон зеленых цветов для покерного стола
        green_lower = np.array([35, 40, 40])
        green_upper = np.array([85, 255, 255])
        
        mask = cv2.inRange(hsv, green_lower, green_upper)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Ищем большой зеленый прямоугольник (стол)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 50000:  # Минимальная площадь стола
                x, y, w, h = cv2.boundingRect(contour)
                # Проверяем пропорции (стол должен быть шире, чем выше)
                if w > h and w > 300 and h > 200:
                    return {
                        'region': (x, y, w, h),
                        'confidence': min(area / 100000, 1.0)
                    }
        
        return None
    
    def _detect_xpoker(self, screenshot: np.ndarray) -> Optional[Dict]:
        """Определяет X-Poker на экране."""
        # Аналогично PPPoker, но с учетом особенностей X-Poker
        # Можно использовать другие цвета, элементы интерфейса
        
        # Пример базовой детекции по размеру и цветам
        height, width = screenshot.shape[:2]
        
        # X-Poker может иметь другую цветовую схему
        # Ищем темные области (часто используются в покерных приложениях)
        gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
        dark_areas = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)[1]
        
        # Анализируем структуру темных областей
        contours, _ = cv2.findContours(dark_areas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 30000:
                x, y, w, h = cv2.boundingRect(contour)
                if w > 250 and h > 150:
                    return {
                        'region': (x, y, w, h),
                        'confidence': 0.7
                    }
        
        return None
    
    def define_game_regions(self, app_info: Dict) -> Dict:
        """
        Определяет игровые области на основе найденного приложения.
        
        Args:
            app_info: Информация о приложении от detect_poker_app()
            
        Returns:
            Dict с координатами различных игровых областей
        """
        app_name = app_info['name']
        region = app_info['region']
        x, y, w, h = region
        
        if app_name == 'pppoker':
            return self._define_pppoker_regions(x, y, w, h)
        elif app_name == 'xpoker':
            return self._define_xpoker_regions(x, y, w, h)
        else:
            return {}
    
    def _define_pppoker_regions(self, x: int, y: int, w: int, h: int) -> Dict:
        """Определяет области для PPPoker."""
        return {
            'cards': (x + int(w*0.4), y + int(h*0.7), int(w*0.2), int(h*0.15)),
            'community_cards': (x + int(w*0.3), y + int(h*0.35), int(w*0.4), int(h*0.15)),
            'pot': (x + int(w*0.45), y + int(h*0.25), int(w*0.1), int(h*0.05)),
            'actions': (x + int(w*0.6), y + int(h*0.8), int(w*0.35), int(h*0.15)),
            'opponents': [
                (x + int(w*0.1), y + int(h*0.1), int(w*0.15), int(h*0.2)),   # Позиция 1
                (x + int(w*0.4), y + int(h*0.05), int(w*0.2), int(h*0.15)),  # Позиция 2
                (x + int(w*0.75), y + int(h*0.1), int(w*0.15), int(h*0.2)),  # Позиция 3
                (x + int(w*0.8), y + int(h*0.4), int(w*0.15), int(h*0.2)),   # Позиция 4
                (x + int(w*0.75), y + int(h*0.65), int(w*0.15), int(h*0.2)), # Позиция 5
                (x + int(w*0.05), y + int(h*0.65), int(w*0.15), int(h*0.2)), # Позиция 6
                (x + int(w*0.05), y + int(h*0.4), int(w*0.15), int(h*0.2)),  # Позиция 7
            ],
            'bet_sizes': (x + int(w*0.4), y + int(h*0.65), int(w*0.2), int(h*0.08))
        }
    
    def _define_xpoker_regions(self, x: int, y: int, w: int, h: int) -> Dict:
        """Определяет области для X-Poker."""
        # Аналогично PPPoker, но с учетом особенностей интерфейса X-Poker
        return {
            'cards': (x + int(w*0.35), y + int(h*0.75), int(w*0.3), int(h*0.2)),
            'community_cards': (x + int(w*0.25), y + int(h*0.4), int(w*0.5), int(h*0.2)),
            'pot': (x + int(w*0.4), y + int(h*0.3), int(w*0.2), int(h*0.08)),
            'actions': (x + int(w*0.5), y + int(h*0.85), int(w*0.45), int(h*0.12)),
            'opponents': [
                (x + int(w*0.05), y + int(h*0.15), int(w*0.2), int(h*0.25)),
                (x + int(w*0.35), y + int(h*0.05), int(w*0.3), int(h*0.2)),
                (x + int(w*0.75), y + int(h*0.15), int(w*0.2), int(h*0.25)),
                (x + int(w*0.8), y + int(h*0.45), int(w*0.15), int(h*0.2)),
                (x + int(w*0.75), y + int(h*0.7), int(w*0.2), int(h*0.25)),
                (x + int(w*0.05), y + int(h*0.7), int(w*0.2), int(h*0.25)),
                (x + int(w*0.0), y + int(h*0.45), int(w*0.15), int(h*0.2)),
            ],
            'bet_sizes': (x + int(w*0.35), y + int(h*0.65), int(w*0.3), int(h*0.1))
        }
    
    def capture_region(self, region_name: str) -> Optional[np.ndarray]:
        """
        Захватывает определенную игровую область.
        
        Args:
            region_name: Название области из game_regions
            
        Returns:
            Изображение области или None
        """
        if region_name not in self.game_regions:
            logger.warning(f"Область {region_name} не определена")
            return None
        
        region = self.game_regions[region_name]
        return self.capture_screen(region)
    
    def click_at_region(self, region_name: str, offset: Tuple[float, float] = (0.5, 0.5)):
        """
        Кликает в определенной игровой области.
        
        Args:
            region_name: Название области
            offset: Смещение в долях от размера области (0.5, 0.5 = центр)
        """
        if region_name not in self.game_regions:
            logger.warning(f"Область {region_name} не определена")
            return
        
        region = self.game_regions[region_name]
        x, y, w, h = region
        
        click_x = x + int(w * offset[0])
        click_y = y + int(h * offset[1])
        
        pyautogui.click(click_x, click_y)
        logger.info(f"Клик в области {region_name} по координатам ({click_x}, {click_y})")
    
    def save_screenshot(self, filename: str, region: Optional[str] = None):
        """Сохраняет скриншот для отладки."""
        if region and region in self.game_regions:
            image = self.capture_region(region)
        else:
            image = self.capture_screen()
        
        if image is not None and image.size > 0:
            cv2.imwrite(filename, image)
            logger.info(f"Скриншот сохранен: {filename}")