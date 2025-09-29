"""
Модуль для обработки изображений и распознавания игровых элементов.
Включает распознавание карт, чипов, кнопок и текста.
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


class ImageProcessor:
    """Класс для обработки изображений и распознавания игровых элементов."""
    
    def __init__(self):
        # Настройка Tesseract для лучшего распознавания
        self.tesseract_config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789AKQJT♠♥♦♣'
        
        # Шаблоны карт (в реальном проекте лучше загружать из файлов)
        self.card_templates = self._init_card_templates()
        
    def _init_card_templates(self) -> Dict:
        """Инициализация шаблонов карт для сопоставления."""
        # В реальном проекте здесь будут загружаться изображения эталонных карт
        return {
            'ranks': {},  # Шаблоны рангов карт
            'suits': {}   # Шаблоны мастей карт
        }
    
    def preprocess_image(self, image: np.ndarray, purpose: str = 'general') -> np.ndarray:
        """
        Предварительная обработка изображения для улучшения распознавания.
        
        Args:
            image: Исходное изображение
            purpose: Цель обработки ('cards', 'text', 'buttons', 'general')
            
        Returns:
            Обработанное изображение
        """
        if image is None or image.size == 0:
            return image
        
        # Конвертируем в градации серого
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        if purpose == 'cards':
            # Для распознавания карт
            # Увеличиваем контрастность
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # Убираем шум
            denoised = cv2.medianBlur(enhanced, 3)
            
            # Увеличиваем изображение для лучшего распознавания
            scale_factor = 2.0
            height, width = denoised.shape
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            resized = cv2.resize(denoised, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            
            return resized
            
        elif purpose == 'text':
            # Для распознавания текста (суммы, имена игроков)
            # Бинаризация изображения
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Морфологические операции для улучшения текста
            kernel = np.ones((2, 2), np.uint8)
            processed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            return processed
            
        elif purpose == 'buttons':
            # Для распознавания кнопок действий
            # Размытие по Гауссу для сглаживания
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Адаптивная пороговая обработка
            adaptive = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                           cv2.THRESH_BINARY, 11, 2)
            
            return adaptive
        
        else:
            # Общая обработка
            # Простое улучшение контрастности
            enhanced = cv2.convertScaleAbs(gray, alpha=1.2, beta=10)
            return enhanced
    
    def recognize_cards(self, card_image: np.ndarray) -> List[Card]:
        """
        Распознает карты на изображении.
        
        Args:
            card_image: Изображение с картами
            
        Returns:
            Список распознанных карт
        """
        if card_image is None or card_image.size == 0:
            return []
        
        cards = []
        processed = self.preprocess_image(card_image, 'cards')
        
        # Поиск контуров карт
        contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            # Фильтруем по размеру (карты должны быть определенного размера)
            area = cv2.contourArea(contour)
            if area < 1000 or area > 50000:
                continue
            
            # Получаем прямоугольник карты
            x, y, w, h = cv2.boundingRect(contour)
            
            # Проверяем пропорции карты
            aspect_ratio = w / h if h > 0 else 0
            if not (0.6 < aspect_ratio < 0.8):  # Типичные пропорции карты
                continue
            
            # Извлекаем область карты
            card_roi = processed[y:y+h, x:x+w]
            
            # Распознаем ранг и масть
            card = self._recognize_single_card(card_roi)
            if card:
                cards.append(card)
        
        return cards
    
    def _recognize_single_card(self, card_roi: np.ndarray) -> Optional[Card]:
        """
        Распознает одну карту.
        
        Args:
            card_roi: Изображение области карты
            
        Returns:
            Объект Card или None
        """
        try:
            # Попытка OCR для распознавания ранга
            text = pytesseract.image_to_string(card_roi, config=self.tesseract_config).strip()
            
            # Парсим результат
            rank, suit = self._parse_card_text(text)
            
            if rank and suit:
                return Card(rank, suit)
            
            # Если OCR не сработал, используем сопоставление с шаблонами
            return self._template_match_card(card_roi)
            
        except Exception as e:
            logger.debug(f\"Ошибка при распознавании карты: {e}\")\n            return None\n    \n    def _parse_card_text(self, text: str) -> Tuple[Optional[str], Optional[str]]:\n        \"\"\"Парсит текст для извлечения ранга и масти карты.\"\"\"\n        if not text:\n            return None, None\n        \n        # Убираем лишние символы\n        text = text.replace(' ', '').replace('\\n', '')\n        \n        rank = None\n        suit = None\n        \n        # Ищем ранг\n        for r in Card.RANKS.keys():\n            if r in text:\n                rank = r\n                break\n        \n        # Ищем масть\n        for symbol, suit_name in Card.SUITS.items():\n            if symbol in text:\n                suit = suit_name\n                break\n        \n        return rank, suit\n    \n    def _template_match_card(self, card_roi: np.ndarray) -> Optional[Card]:\n        \"\"\"Использует сопоставление с шаблонами для распознавания карты.\"\"\"\n        # Здесь будет реализация сопоставления с заранее подготовленными\n        # шаблонами рангов и мастей карт\n        # Пока возвращаем None\n        return None\n    \n    def recognize_text(self, image: np.ndarray, text_type: str = 'general') -> str:\n        \"\"\"\n        Распознает текст на изображении.\n        \n        Args:\n            image: Изображение с текстом\n            text_type: Тип текста ('numbers', 'names', 'general')\n            \n        Returns:\n            Распознанный текст\n        \"\"\"\n        if image is None or image.size == 0:\n            return \"\"\n        \n        processed = self.preprocess_image(image, 'text')\n        \n        # Настройка конфигурации для разных типов текста\n        if text_type == 'numbers':\n            config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789.,$ '\n        elif text_type == 'names':\n            config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_ '\n        else:\n            config = r'--oem 3 --psm 6'\n        \n        try:\n            text = pytesseract.image_to_string(processed, config=config)\n            return text.strip()\n        except Exception as e:\n            logger.debug(f\"Ошибка при распознавании текста: {e}\")\n            return \"\"\n    \n    def extract_pot_amount(self, pot_image: np.ndarray) -> Optional[float]:\n        \"\"\"Извлекает размер банка из изображения.\"\"\"\n        text = self.recognize_text(pot_image, 'numbers')\n        \n        # Ищем числа в тексте\n        numbers = re.findall(r'[\\d,]+\\.?\\d*', text)\n        \n        if numbers:\n            try:\n                # Убираем запятые и конвертируем в float\n                amount_str = numbers[0].replace(',', '')\n                return float(amount_str)\n            except ValueError:\n                pass\n        \n        return None\n    \n    def extract_bet_amount(self, bet_image: np.ndarray) -> Optional[float]:\n        \"\"\"Извлекает размер ставки из изображения.\"\"\"\n        return self.extract_pot_amount(bet_image)  # Используем ту же логику\n    \n    def detect_action_buttons(self, action_image: np.ndarray) -> Dict[str, Tuple[int, int]]:\n        \"\"\"\n        Определяет доступные кнопки действий и их позиции.\n        \n        Args:\n            action_image: Изображение области с кнопками\n            \n        Returns:\n            Словарь {действие: (x, y)} с координатами кнопок\n        \"\"\"\n        if action_image is None or action_image.size == 0:\n            return {}\n        \n        buttons = {}\n        processed = self.preprocess_image(action_image, 'buttons')\n        \n        # Поиск кнопок по контурам\n        contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)\n        \n        for contour in contours:\n            # Фильтрация по размеру (кнопки имеют определенный размер)\n            area = cv2.contourArea(contour)\n            if area < 500 or area > 10000:\n                continue\n            \n            x, y, w, h = cv2.boundingRect(contour)\n            \n            # Извлекаем область кнопки\n            button_roi = action_image[y:y+h, x:x+w]\n            \n            # Распознаем текст на кнопке\n            button_text = self.recognize_text(button_roi, 'names').lower()\n            \n            # Определяем тип кнопки по тексту\n            button_center = (x + w//2, y + h//2)\n            \n            if 'fold' in button_text or 'фолд' in button_text:\n                buttons['fold'] = button_center\n            elif 'call' in button_text or 'колл' in button_text:\n                buttons['call'] = button_center\n            elif 'check' in button_text or 'чек' in button_text:\n                buttons['check'] = button_center\n            elif 'raise' in button_text or 'bet' in button_text or 'рейз' in button_text or 'бет' in button_text:\n                buttons['raise'] = button_center\n            elif 'all' in button_text and 'in' in button_text or 'олл' in button_text:\n                buttons['all_in'] = button_center\n        \n        return buttons\n    \n    def detect_opponent_info(self, opponent_image: np.ndarray) -> Dict:\n        \"\"\"\n        Извлекает информацию об оппоненте из его области.\n        \n        Args:\n            opponent_image: Изображение области оппонента\n            \n        Returns:\n            Словарь с информацией об оппоненте\n        \"\"\"\n        if opponent_image is None or opponent_image.size == 0:\n            return {}\n        \n        info = {\n            'name': '',\n            'stack': 0.0,\n            'bet': 0.0,\n            'is_active': False,\n            'position': ''\n        }\n        \n        # Разделяем изображение на области (имя, стек, ставка)\n        h, w = opponent_image.shape[:2]\n        \n        # Верхняя часть - имя игрока\n        name_roi = opponent_image[0:h//3, :]\n        info['name'] = self.recognize_text(name_roi, 'names')\n        \n        # Средняя часть - размер стека\n        stack_roi = opponent_image[h//3:2*h//3, :]\n        stack_text = self.recognize_text(stack_roi, 'numbers')\n        stack_amount = self._extract_amount_from_text(stack_text)\n        if stack_amount:\n            info['stack'] = stack_amount\n        \n        # Нижняя часть - текущая ставка\n        bet_roi = opponent_image[2*h//3:, :]\n        bet_text = self.recognize_text(bet_roi, 'numbers')\n        bet_amount = self._extract_amount_from_text(bet_text)\n        if bet_amount:\n            info['bet'] = bet_amount\n        \n        # Определяем активность по цветам (зависит от приложения)\n        info['is_active'] = self._detect_player_activity(opponent_image)\n        \n        return info\n    \n    def _extract_amount_from_text(self, text: str) -> Optional[float]:\n        \"\"\"Извлекает денежную сумму из текста.\"\"\"\n        if not text:\n            return None\n        \n        # Убираем лишние символы и ищем числа\n        cleaned_text = re.sub(r'[^\\d.,]', '', text)\n        numbers = re.findall(r'[\\d,]+\\.?\\d*', cleaned_text)\n        \n        if numbers:\n            try:\n                amount_str = numbers[0].replace(',', '')\n                return float(amount_str)\n            except ValueError:\n                pass\n        \n        return None\n    \n    def _detect_player_activity(self, player_image: np.ndarray) -> bool:\n        \"\"\"Определяет, активен ли игрок (его ход или он в игре).\"\"\"\n        # Анализируем цвета изображения\n        # Активные игроки обычно выделяются цветом\n        \n        # Конвертируем в HSV для анализа цветов\n        hsv = cv2.cvtColor(player_image, cv2.COLOR_BGR2HSV)\n        \n        # Ищем яркие или характерные цвета активности\n        # Например, зеленый или синий цвет рамки\n        \n        # Диапазон для зеленых оттенков (активность)\n        green_lower = np.array([35, 50, 50])\n        green_upper = np.array([85, 255, 255])\n        green_mask = cv2.inRange(hsv, green_lower, green_upper)\n        \n        # Диапазон для синих оттенков\n        blue_lower = np.array([100, 50, 50])\n        blue_upper = np.array([130, 255, 255])\n        blue_mask = cv2.inRange(hsv, blue_lower, blue_upper)\n        \n        # Если есть достаточно пикселей активных цветов\n        green_ratio = np.sum(green_mask > 0) / green_mask.size\n        blue_ratio = np.sum(blue_mask > 0) / blue_mask.size\n        \n        return (green_ratio > 0.01) or (blue_ratio > 0.01)\n    \n    def save_debug_image(self, image: np.ndarray, filename: str, annotations: List[Dict] = None):\n        \"\"\"\n        Сохраняет изображение с аннотациями для отладки.\n        \n        Args:\n            image: Исходное изображение\n            filename: Имя файла для сохранения\n            annotations: Список аннотаций для отображения\n        \"\"\"\n        if image is None or image.size == 0:\n            return\n        \n        debug_image = image.copy()\n        \n        if annotations:\n            for ann in annotations:\n                if ann['type'] == 'rectangle':\n                    x, y, w, h = ann['rect']\n                    cv2.rectangle(debug_image, (x, y), (x+w, y+h), ann.get('color', (0, 255, 0)), 2)\n                elif ann['type'] == 'text':\n                    x, y = ann['position']\n                    text = ann['text']\n                    cv2.putText(debug_image, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, \n                               0.7, ann.get('color', (255, 255, 255)), 2)\n        \n        cv2.imwrite(filename, debug_image)\n        logger.info(f\"Отладочное изображение сохранено: {filename}\")"