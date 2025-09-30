"""
Система template matching для карт PPPoker на основе изображений с Google Drive.
"""

import cv2
import numpy as np
import os
import logging
from typing import Dict, Optional, List, Tuple
import requests
from urllib.parse import parse_qs, urlparse

logger = logging.getLogger(__name__)


class PPPokerCardTemplates:
    """Система template matching для карт PPPoker."""
    
    def __init__(self, templates_dir: str = "card_templates"):
        self.templates_dir = templates_dir
        self.rank_templates = {}
        self.suit_templates = {}
        
        # Google Drive файлы карт (из твоей ссылки)
        self.card_files = {
            # Ранги с мастями для полных шаблонов
            '2c': '2c.jpg', '2d': '2d.jpg', '2h': '2h.jpg', '2s': '2s.jpg',
            '3c': '3c.jpg', '3d': '3d.jpg', '3h': '3h.jpg', '3s': '3s.jpg',
            '4c': '4c.jpg', '4d': '4d.jpg', '4h': '4h.jpg', '4s': '4s.jpg',
            '5c': '5c.jpg', '5d': '5d.jpg', '5h': '5h.jpg', '5s': '5s.jpg',
            '6c': '6c.jpg', '6d': '6d.jpg', '6h': '6h.jpg', '6s': '6s.jpg',
            '7c': '7c.jpg', '7d': '7d.jpg', '7h': '7h.jpg', '7s': '7s.jpg',
            '8c': '8c.jpg', '8d': '8d.jpg', '8h': '8h.jpg', '8s': '8s.jpg',
            '9c': '9c.jpg', '9d': '9d.jpg', '9h': '9h.jpg', '9s': '9s.jpg',
            'Tc': '10c.jpg', 'Td': '10d.jpg', 'Th': '10h.jpg', 'Ts': '10s.jpg',
            'Jc': 'Jc.jpg', 'Jd': 'Jd.jpg', 'Jh': 'Jh.jpg', 'Js': 'Js.jpg',
            'Qc': 'Qc.jpg', 'Qd': 'Qd.jpg', 'Qh': 'Qh.jpg', 'Qs': 'Qs.jpg',
            'Kc': 'Kc.jpg', 'Kd': 'Kd.jpg', 'Kh': 'Kh.jpg', 'Ks': 'Ks.jpg',
            'Ac': 'Ac.jpg', 'Ad': 'Ad.jpg', 'Ah': 'Ah.jpg', 'As': 'As.jpg'
        }
        
        # Создаем папку для шаблонов
        os.makedirs(self.templates_dir, exist_ok=True)
    
    def download_card_templates(self, drive_folder_id: str = "1aTCSVx3gsMC09Wr_l4vvv9A6yAEr40uF"):
        """
        Загружает изображения карт с Google Drive.
        Примечание: Google Drive требует особой обработки для массовой загрузки.
        """
        logger.info("Загрузка шаблонов карт...")
        
        # Для демонстрации - создаем заглушки шаблонов
        # В реальности потребуется специальная интеграция с Google Drive API
        self._create_demo_templates()
        
        logger.info(f"Шаблоны загружены в {self.templates_dir}/")
    
    def _create_demo_templates(self):
        """Создает демонстрационные шаблоны для тестирования."""
        logger.info("Создание демонстрационных шаблонов...")
        
        # Создаем простые шаблоны для рангов
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        suits = ['c', 'd', 'h', 's']
        
        for rank in ranks:
            for suit in suits:
                # Создаем простое изображение 30x40 для каждой карты
                template = np.ones((40, 30, 3), dtype=np.uint8) * 255  # Белый фон
                
                # Добавляем цвет в зависимости от масти (как в PPPoker)
                if suit == 'c':  # Трефы - зеленый
                    color = (0, 255, 0)
                elif suit == 'd':  # Бубны - синий  
                    color = (255, 0, 0)
                elif suit == 'h':  # Червы - красный
                    color = (0, 0, 255)
                else:  # Пики - черный
                    color = (0, 0, 0)
                
                # Добавляем цветной прямоугольник для масти
                cv2.rectangle(template, (5, 25), (25, 35), color, -1)
                
                # Добавляем текст для ранга
                cv2.putText(template, rank, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
                
                # Сохраняем шаблон
                filename = f"{rank}{suit}.jpg"
                filepath = os.path.join(self.templates_dir, filename)
                cv2.imwrite(filepath, template)
    
    def load_templates(self):
        """Загружает все шаблоны карт в память."""
        logger.info("Загрузка шаблонов в память...")
        
        if not os.path.exists(self.templates_dir):
            logger.warning(f"Папка шаблонов {self.templates_dir} не найдена. Создаем демо-шаблоны...")
            self.download_card_templates()
        
        # Загружаем все файлы шаблонов
        for card_code, filename in self.card_files.items():
            filepath = os.path.join(self.templates_dir, filename)
            
            if os.path.exists(filepath):
                template = cv2.imread(filepath)
                if template is not None:
                    rank = card_code[0]  # Первый символ - ранг
                    suit = card_code[1]  # Второй символ - масть
                    
                    # Сохраняем полный шаблон карты
                    self.rank_templates[card_code] = template
                    
                    # Также сохраняем отдельно области ранга и масти
                    h, w = template.shape[:2]
                    rank_roi = template[0:h//3, 0:w//3]  # Верхний левый угол
                    suit_roi = template[h//4:h//2, 0:w//3]  # Чуть ниже ранга
                    
                    if rank not in self.rank_templates:
                        self.rank_templates[rank] = []
                    self.rank_templates[rank].append(rank_roi)
                    
                    if suit not in self.suit_templates:
                        self.suit_templates[suit] = []
                    self.suit_templates[suit].append(suit_roi)
        
        logger.info(f"Загружено {len(self.rank_templates)} шаблонов рангов и {len(self.suit_templates)} шаблонов мастей")
    
    def match_card_rank(self, card_roi: np.ndarray, threshold: float = 0.7) -> Optional[str]:
        """Определяет ранг карты через template matching."""
        if card_roi is None or card_roi.size == 0:
            return None
        
        if not self.rank_templates:
            self.load_templates()
        
        best_match = None
        best_score = 0
        
        # Тестируем все шаблоны рангов
        for rank, templates in self.rank_templates.items():
            if isinstance(templates, list):
                for template in templates:
                    score = self._template_match_score(card_roi, template)
                    if score > best_score and score > threshold:
                        best_score = score
                        best_match = rank
        
        if best_match:
            logger.debug(f"Rank matched: {best_match} (score: {best_score:.3f})")
        
        return best_match
    
    def match_card_suit(self, card_roi: np.ndarray, threshold: float = 0.7) -> Optional[str]:
        """Определяет масть карты через template matching."""
        if card_roi is None or card_roi.size == 0:
            return None
        
        if not self.suit_templates:
            self.load_templates()
        
        best_match = None
        best_score = 0
        
        # Конвертируем коды мастей в полные названия
        suit_mapping = {
            'c': 'clubs',
            'd': 'diamonds', 
            'h': 'hearts',
            's': 'spades'
        }
        
        # Тестируем все шаблоны мастей
        for suit_code, templates in self.suit_templates.items():
            if isinstance(templates, list):
                for template in templates:
                    score = self._template_match_score(card_roi, template)
                    if score > best_score and score > threshold:
                        best_score = score
                        best_match = suit_mapping.get(suit_code, suit_code)
        
        if best_match:
            logger.debug(f"Suit matched: {best_match} (score: {best_score:.3f})")
        
        return best_match
    
    def match_full_card(self, card_image: np.ndarray, threshold: float = 0.8) -> Optional[Tuple[str, str]]:
        """Определяет полную карту (ранг + масть) через template matching."""
        if card_image is None or card_image.size == 0:
            return None
        
        if not self.rank_templates:
            self.load_templates()
        
        best_match = None
        best_score = 0
        
        # Тестируем все полные шаблоны карт
        for card_code, template in self.rank_templates.items():
            if len(card_code) == 2:  # Полный код карты (например "As", "Kh")
                if isinstance(template, np.ndarray):
                    score = self._template_match_score(card_image, template)
                    if score > best_score and score > threshold:
                        best_score = score
                        best_match = (card_code[0], card_code[1])  # (ранг, масть)
        
        if best_match:
            logger.debug(f"Full card matched: {best_match[0]}{best_match[1]} (score: {best_score:.3f})")
        
        return best_match
    
    def _template_match_score(self, image: np.ndarray, template: np.ndarray) -> float:
        """Вычисляет оценку similarity между изображением и шаблоном."""
        try:
            # Изменяем размер изображения под шаблон
            h, w = template.shape[:2]
            resized = cv2.resize(image, (w, h))
            
            # Template matching
            result = cv2.matchTemplate(resized, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            
            return max_val
        except Exception as e:
            logger.debug(f"Template matching error: {e}")
            return 0.0
    
    def get_available_cards(self) -> List[str]:
        """Возвращает список доступных шаблонов карт."""
        return list(self.card_files.keys())
    
    def clear_cache(self):
        """Очищает кэш загруженных шаблонов."""
        self.rank_templates.clear()
        self.suit_templates.clear()
        logger.info("Template cache cleared")