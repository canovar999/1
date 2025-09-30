"""
Модуль для обработки изображений и распознавания игровых элементов.
Настроен специально для PPPoker на основе реальных скриншотов.
"""

import cv2
import numpy as np
import pytesseract
from PIL import Image
from typing import List, Tuple, Optional, Dict
import re
import logging

logger = logging.getLogger(__name__)


class Card:
    """Представление игральной карты."""
    
    SUITS = {'♠': 'spades', '♥': 'hearts', '♦': 'diamonds', '♣': 'clubs'}
    SUIT_SYMBOLS = {'s': '♠', 'h': '♥', 'd': '♦', 'c': '♣'}
    RANKS = {'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10, 
             '9': 9, '8': 8, '7': 7, '6': 6, '5': 5, '4': 4, '3': 3, '2': 2}
    
    def __init__(self, rank: str, suit: str):
        self.rank = rank.upper()
        self.suit = suit.lower()
        self.rank_value = self.RANKS.get(self.rank, 0)
    
    def __str__(self):
        return f"{self.rank}{self.SUIT_SYMBOLS.get(self.suit, self.suit)}"
    
    def __repr__(self):
        return f"Card('{self.rank}', '{self.suit}')"
    
    def __eq__(self, other):
        return isinstance(other, Card) and self.rank == other.rank and self.suit == other.suit


class PPPokerImageProcessor:
    """Обработчик изображений, специально настроенный для PPPoker."""
    
    def __init__(self):
        # Настройка Tesseract для PPPoker
        self.tesseract_config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789AKQJT♠♥♦♣'
        
        # Настройки для PPPoker (на основе скриншотов)
        self.pppoker_settings = {
            'card_size': (60, 80),  # Примерный размер карт в PPPoker
            'button_height': 50,    # Высота кнопок действий
            'min_button_width': 80, # Минимальная ширина кнопок
        }
        
        # Цвета кнопок PPPoker (BGR)
        self.button_colors = {
            'fold': [(0, 0, 139), (50, 50, 200)],      # Красная кнопка Fold
            'call': [(0, 100, 0), (100, 255, 100)],    # Зеленая кнопка Call
            'raise': [(0, 100, 139), (50, 200, 255)],  # Оранжевая кнопка Raise
            'check': [(0, 100, 0), (100, 255, 100)]    # Зеленая кнопка Check
        }
        
        # Инициализируем template matching систему
        try:
            from poker_bot.vision.card_templates import PPPokerCardTemplates
            self.card_templates = PPPokerCardTemplates()
            logger.info("Template matching система инициализирована")
        except ImportError as e:
            logger.warning(f"Template matching недоступен: {e}")
            self.card_templates = None
        
        # Инициализируем систему распознавания частичных карт
        try:
            from poker_bot.vision.partial_card_recognizer import PartialCardRecognizer
            self.partial_recognizer = PartialCardRecognizer()
            logger.info("Partial card recognizer инициализирован")
        except ImportError as e:
            logger.warning(f"Partial recognizer недоступен: {e}")
            self.partial_recognizer = None
    
    def preprocess_card_image(self, card_image: np.ndarray) -> np.ndarray:
        """Предобработка изображения карты для лучшего OCR."""
        if card_image is None or card_image.size == 0:
            return card_image
        
        # Конвертируем в градации серого
        if len(card_image.shape) == 3:
            gray = cv2.cvtColor(card_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = card_image.copy()
        
        # Увеличиваем контрастность
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4))
        enhanced = clahe.apply(gray)
        
        # Бинаризация (карты в PPPoker белые с черным текстом)
        _, binary = cv2.threshold(enhanced, 128, 255, cv2.THRESH_BINARY)
        
        # Увеличиваем изображение для лучшего OCR
        scale_factor = 3.0
        height, width = binary.shape
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)
        resized = cv2.resize(binary, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
        
        # Дополнительная фильтрация шума
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(resized, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def recognize_card_rank(self, card_image: np.ndarray) -> Optional[str]:
        """Распознает ранг карты (A, K, Q, J, T, 9-2), включая частичные/обрезанные изображения."""
        if card_image is None or card_image.size == 0:
            return None
        
        # Обрезаем только верхний левый угол карты (там ранг)
        h, w = card_image.shape[:2]
        rank_roi = card_image[0:h//3, 0:w//3]
        
        # Предобрабатываем для OCR
        processed = self.preprocess_card_image(rank_roi)
        
        try:
            # OCR с ограниченным набором символов
            config = r'--oem 3 --psm 10 -c tessedit_char_whitelist=AKQJT23456789H'
            text = pytesseract.image_to_string(processed, config=config).strip()
            
            # Специальная проверка: "H" может быть левой половиной "A"
            if text == 'H' or 'H' in text:
                if self.partial_recognizer:
                    partial_rank = self.partial_recognizer.recognize_partial_rank(rank_roi)
                    if partial_rank:
                        logger.info(f"Частичное распознавание: H → {partial_rank}")
                        return partial_rank
            
            # Очищаем результат
            text = re.sub(r'[^AKQJT23456789]', '', text)
            
            if text and len(text) >= 1:
                rank = text[0]
                if rank in Card.RANKS:
                    return rank
            
            # Если OCR не сработал, пробуем частичное распознавание
            if self.partial_recognizer:
                partial_rank = self.partial_recognizer.recognize_partial_rank(rank_roi)
                if partial_rank:
                    logger.info(f"Частичное распознавание: {partial_rank}")
                    return partial_rank
            
            # Если и это не сработало, пробуем template matching
            return self._template_match_rank(rank_roi)
            
        except Exception as e:
            logger.debug(f"Ошибка OCR ранга: {e}")
            
            # Fallback на частичное распознавание
            if self.partial_recognizer:
                partial_rank = self.partial_recognizer.recognize_partial_rank(rank_roi)
                if partial_rank:
                    return partial_rank
            
            return self._template_match_rank(rank_roi)
    
    def recognize_card_suit(self, card_image: np.ndarray) -> Optional[str]:
        """Распознает масть карты (♠♥♦♣)."""
        if card_image is None or card_image.size == 0:
            return None
        
        # Обрезаем только верхний левый угол карты (там масть)
        h, w = card_image.shape[:2]
        suit_roi = card_image[h//4:h//2, 0:w//3]
        
        # Анализируем цвет для определения масти
        suit = self._detect_suit_by_color(suit_roi)
        if suit:
            return suit
        
        # Если по цвету не определилось, используем OCR
        try:
            processed = self.preprocess_card_image(suit_roi)
            config = r'--oem 3 --psm 10 -c tessedit_char_whitelist=♠♥♦♣'
            text = pytesseract.image_to_string(processed, config=config).strip()
            
            for symbol, suit_name in Card.SUITS.items():
                if symbol in text:
                    return suit_name
            
            return self._template_match_suit(suit_roi)
            
        except Exception as e:
            logger.debug(f"Ошибка OCR масти: {e}")
            return self._template_match_suit(suit_roi)
    
    def _detect_suit_by_color(self, suit_roi: np.ndarray) -> Optional[str]:
        """Определяет масть по цвету PPPoker: зеленый=трефы, синий=бубны, красный=червы, черный=пики."""
        if suit_roi is None or suit_roi.size == 0:
            return None
        
        # Конвертируем в HSV для анализа цветов
        if len(suit_roi.shape) == 3:
            hsv = cv2.cvtColor(suit_roi, cv2.COLOR_BGR2HSV)
            
            # Диапазоны цветов для PPPoker мастей
            
            # ЗЕЛЕНЫЙ - Трефы (♣)
            green_lower = np.array([35, 40, 40])
            green_upper = np.array([85, 255, 255])
            green_mask = cv2.inRange(hsv, green_lower, green_upper)
            green_ratio = np.sum(green_mask > 0) / green_mask.size
            
            # СИНИЙ - Бубны (♦)  
            blue_lower = np.array([100, 50, 50])
            blue_upper = np.array([130, 255, 255])
            blue_mask = cv2.inRange(hsv, blue_lower, blue_upper)
            blue_ratio = np.sum(blue_mask > 0) / blue_mask.size
            
            # КРАСНЫЙ - Червы (♥)
            red_lower1 = np.array([0, 50, 50])
            red_upper1 = np.array([10, 255, 255])
            red_lower2 = np.array([160, 50, 50])
            red_upper2 = np.array([180, 255, 255])
            red_mask1 = cv2.inRange(hsv, red_lower1, red_upper1)
            red_mask2 = cv2.inRange(hsv, red_lower2, red_upper2)
            red_mask = cv2.bitwise_or(red_mask1, red_mask2)
            red_ratio = np.sum(red_mask > 0) / red_mask.size
            
            # Определяем масть по наиболее представленному цвету
            color_ratios = {
                'clubs': green_ratio,      # Зеленый = Трефы
                'diamonds': blue_ratio,    # Синий = Бубны
                'hearts': red_ratio        # Красный = Червы
            }
            
            # Находим цвет с максимальным соотношением
            best_suit = max(color_ratios.items(), key=lambda x: x[1])
            
            # Возвращаем масть если цвета достаточно (порог 5%)
            if best_suit[1] > 0.05:
                logger.debug(f"Detected suit by color: {best_suit[0]} ({best_suit[1]:.2%})")
                return best_suit[0]
        
        # Если цветная детекция не сработала, возвращаем пики (черный по умолчанию)
        return 'spades'
    
    def _template_match_rank(self, rank_roi: np.ndarray) -> Optional[str]:
        """Template matching для рангов карт."""
        if rank_roi is None or rank_roi.size == 0:
            return None
        
        # Используем систему template matching если доступна
        if self.card_templates:
            return self.card_templates.match_card_rank(rank_roi, threshold=0.7)
        
        return None
    
    def _template_match_suit(self, suit_roi: np.ndarray) -> Optional[str]:
        """Template matching для мастей карт."""
        if suit_roi is None or suit_roi.size == 0:
            return None
        
        # Используем систему template matching если доступна
        if self.card_templates:
            return self.card_templates.match_card_suit(suit_roi, threshold=0.7)
        
        # Fallback - анализ формы для черных мастей
        if len(suit_roi.shape) == 3:
            gray = cv2.cvtColor(suit_roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = suit_roi.copy()
        
        # Бинаризация
        _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
        
        # Поиск контуров
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            largest_contour = max(contours, key=lambda c: cv2.contourArea(c))
            
            # Анализ формы контура
            area = cv2.contourArea(largest_contour)
            perimeter = cv2.arcLength(largest_contour, True)
            
            if area > 50 and perimeter > 0:
                # Простая эвристика различения пик и треф
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                
                if circularity > 0.6:  # Более круглая форма = трефы
                    return 'clubs'
                else:  # Более вытянутая форма = пики
                    return 'spades'
        
        return 'spades'  # По умолчанию пики для черных
    
    def recognize_card(self, card_image: np.ndarray) -> Optional[Card]:
        """Распознает полную карту (ранг + масть)."""
        if card_image is None or card_image.size == 0:
            return None
        
        rank = self.recognize_card_rank(card_image)
        suit = self.recognize_card_suit(card_image)
        
        if rank and suit:
            return Card(rank, suit)
        
        return None
    
    def find_cards_on_table(self, table_image: np.ndarray) -> List[Card]:
        """Находит все карты на столе (общие карты)."""
        cards = []
        if table_image is None or table_image.size == 0:
            return cards
        
        # Поиск белых прямоугольников (карт)
        gray = cv2.cvtColor(table_image, cv2.COLOR_BGR2GRAY)
        
        # Пороговая обработка для выделения белых областей (карт)
        _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
        
        # Поиск контуров
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Фильтруем по размеру (карты должны быть определенного размера)
            if 2000 < area < 8000:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Проверяем пропорции карты (примерно 3:4)
                aspect_ratio = w / h if h > 0 else 0
                if 0.6 < aspect_ratio < 0.8:
                    # Извлекаем карту
                    card_roi = table_image[y:y+h, x:x+w]
                    card = self.recognize_card(card_roi)
                    
                    if card:
                        cards.append(card)
        
        return cards
    
    def find_my_cards(self, table_image: np.ndarray) -> List[Card]:
        """Находит карты игрока (внизу справа)."""
        if table_image is None or table_image.size == 0:
            return []
        
        # Область моих карт - правый нижний угол
        h, w = table_image.shape[:2]
        my_cards_area = table_image[int(h*0.75):h, int(w*0.6):w]
        
        return self.find_cards_on_table(my_cards_area)
    
    def detect_pot_amount(self, table_image: np.ndarray) -> Optional[float]:
        """Определяет размер банка."""
        if table_image is None or table_image.size == 0:
            return None
        
        # Область банка - центр экрана
        h, w = table_image.shape[:2]
        pot_area = table_image[int(h*0.3):int(h*0.5), int(w*0.3):int(w*0.7)]
        
        # OCR для поиска "Pot: X BB"
        try:
            text = pytesseract.image_to_string(pot_area, config=r'--oem 3 --psm 6')
            
            # Ищем паттерн "Pot: число BB"
            pot_pattern = r'Pot:?\s*(\d+(?:\.\d+)?)\s*BB'
            match = re.search(pot_pattern, text, re.IGNORECASE)
            
            if match:
                return float(match.group(1))
                
        except Exception as e:
            logger.debug(f"Ошибка OCR банка: {e}")
        
        return None
    
    def detect_action_buttons(self, table_image: np.ndarray) -> Dict[str, Tuple[int, int]]:
        """Находит кнопки действий и их координаты."""
        buttons = {}
        if table_image is None or table_image.size == 0:
            return buttons
        
        # Область кнопок - нижняя часть экрана
        h, w = table_image.shape[:2]
        button_area = table_image[int(h*0.85):h, :]
        
        # Поиск кнопок по цветам
        buttons.update(self._find_buttons_by_color(button_area, h, w))
        
        # Дополнительный поиск по тексту
        buttons.update(self._find_buttons_by_text(button_area, h, w))
        
        return buttons
    
    def _find_buttons_by_color(self, button_area: np.ndarray, full_h: int, full_w: int) -> Dict[str, Tuple[int, int]]:
        """Находит кнопки по характерным цветам."""
        buttons = {}
        
        # Конвертируем в HSV для лучшего поиска цветов
        hsv = cv2.cvtColor(button_area, cv2.COLOR_BGR2HSV)
        
        # Поиск красной кнопки (Fold)
        red_lower = np.array([0, 100, 100])
        red_upper = np.array([10, 255, 255])
        red_mask = cv2.inRange(hsv, red_lower, red_upper)
        
        contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 1000:  # Достаточно большая область
                x, y, w, h = cv2.boundingRect(contour)
                buttons['fold'] = (x + w//2, int(full_h*0.85) + y + h//2)
                break
        
        # Поиск зеленой кнопки (Call/Check)
        green_lower = np.array([40, 100, 100])
        green_upper = np.array([80, 255, 255])
        green_mask = cv2.inRange(hsv, green_lower, green_upper)
        
        contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 1000:
                x, y, w, h = cv2.boundingRect(contour)
                # Определяем по позиции - левая зеленая кнопка обычно Call/Check
                if x < button_area.shape[1] // 2:
                    buttons['call'] = (x + w//2, int(full_h*0.85) + y + h//2)
                    buttons['check'] = (x + w//2, int(full_h*0.85) + y + h//2)
                    break
        
        # Поиск оранжевой кнопки (Raise)
        orange_lower = np.array([10, 100, 100])
        orange_upper = np.array([25, 255, 255])
        orange_mask = cv2.inRange(hsv, orange_lower, orange_upper)
        
        contours, _ = cv2.findContours(orange_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 1000:
                x, y, w, h = cv2.boundingRect(contour)
                buttons['raise'] = (x + w//2, int(full_h*0.85) + y + h//2)
                break
        
        return buttons
    
    def _find_buttons_by_text(self, button_area: np.ndarray, full_h: int, full_w: int) -> Dict[str, Tuple[int, int]]:
        """Находит кнопки по тексту (дополнительный метод)."""
        buttons = {}
        
        try:
            # OCR всей области кнопок
            text = pytesseract.image_to_string(button_area, config=r'--oem 3 --psm 6')
            
            # Если находим текст кнопок, добавляем примерные координаты
            button_width = button_area.shape[1] // 3
            button_y = int(full_h * 0.92)
            
            if 'Fold' in text:
                buttons['fold'] = (button_width // 2, button_y)
            
            if 'Call' in text or 'Check' in text:
                buttons['call'] = (button_width + button_width // 2, button_y)
                buttons['check'] = (button_width + button_width // 2, button_y)
            
            if 'Raise' in text:
                buttons['raise'] = (button_width * 2 + button_width // 2, button_y)
                
        except Exception as e:
            logger.debug(f"Ошибка OCR кнопок: {e}")
        
        return buttons