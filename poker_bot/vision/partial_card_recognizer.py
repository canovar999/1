"""
Система распознавания частичных/обрезанных карт PPPoker.
Работает с неполными изображениями, где видна только часть ранга или масти.
"""

import cv2
import numpy as np
import logging
from typing import Optional, Tuple, List

logger = logging.getLogger(__name__)


class PartialCardRecognizer:
    """Распознавание частичных/обрезанных карт."""
    
    def __init__(self):
        # Паттерны частичных символов для рангов
        self.partial_rank_patterns = {
            # Частичная "10" - ПРИОРИТЕТ! Обрезанная 10 выглядит как "H", "11", "|0"
            'T_middle': ['H', 'II', '11', 'Н'],  # Середина 10 (1|0) выглядит как H
            'T_left': ['1', 'I', '|'],           # Только "1"
            'T_right': ['0', 'O', 'o'],          # Только "0"
            
            # Левая половина буквы "A" выглядит как "H" или "Λ" (НО 10 приоритетнее!)
            'A_left': ['Λ', '∧', '/\\', '^'],
            'A_right': ['A', '∨', '\\/'],
            
            # Частичные "K"
            'K_left': ['I', '|', 'l'],
            'K_right': ['K', '<', 'X'],
            
            # Частичные "Q"  
            'Q_left': ['C', '(', 'O'],
            'Q_right': ['O', ')', 'Q'],
            
            # Частичные "J"
            'J_left': ['J', '⌐', '┐'],
            'J_right': ['J', '⌐'],
        }
        
        # Геометрические признаки для частичных символов
        self.shape_features = {
            'A_left': {
                'vertical_lines': 2,      # Две вертикальные линии
                'diagonal_top': True,     # Диагональ вверху
                'horizontal_middle': True # Горизонтальная перекладина
            },
            'K_left': {
                'vertical_lines': 1,
                'diagonal_lines': 0
            },
            'Q_left': {
                'curves': True,
                'closed_shape': False
            },
            'J_left': {
                'hook_top': True,
                'vertical_line': True
            }
        }
    
    def recognize_partial_rank(self, rank_roi: np.ndarray, color_hint: Optional[str] = None) -> Optional[str]:
        """
        Распознает ранг карты по частичному/обрезанному изображению.
        
        Args:
            rank_roi: Область изображения с частичным рангом
            color_hint: Подсказка о цвете (для контекста)
        
        Returns:
            Распознанный ранг или None
        """
        if rank_roi is None or rank_roi.size == 0:
            return None
        
        # Метод 1: Анализ геометрической формы
        geometric_rank = self._analyze_geometry(rank_roi)
        if geometric_rank:
            logger.info(f"Geometric recognition: {geometric_rank}")
            return geometric_rank
        
        # Метод 2: Анализ краев и контуров
        edge_rank = self._analyze_edges(rank_roi)
        if edge_rank:
            logger.info(f"Edge-based recognition: {edge_rank}")
            return edge_rank
        
        # Метод 3: Симметрия и пропорции
        symmetry_rank = self._analyze_symmetry(rank_roi)
        if symmetry_rank:
            logger.info(f"Symmetry recognition: {symmetry_rank}")
            return symmetry_rank
        
        return None
    
    def _analyze_geometry(self, roi: np.ndarray) -> Optional[str]:
        """Анализ геометрической формы частичного символа."""
        if len(roi.shape) == 3:
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi.copy()
        
        # Бинаризация
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Поиск контуров
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return None
        
        # Берем самый большой контур
        # Используем функцию сортировки по площади
        main_contour = max(contours, key=lambda c: cv2.contourArea(c))
        
        # Геометрические признаки
        features = self._extract_geometric_features(main_contour, binary)
        
        # Сопоставляем с известными паттернами
        return self._match_features_to_rank(features)
    
    def _extract_geometric_features(self, contour: np.ndarray, binary: np.ndarray) -> dict:
        """Извлекает геометрические признаки из контура."""
        features = {}
        
        # Площадь и периметр
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        features['area'] = area
        features['perimeter'] = perimeter
        
        # Соотношение сторон bbox
        x, y, w, h = cv2.boundingRect(contour)
        features['aspect_ratio'] = w / h if h > 0 else 0
        features['width'] = w
        features['height'] = h
        
        # Циркулярность (насколько похоже на круг)
        if perimeter > 0:
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            features['circularity'] = circularity
        else:
            features['circularity'] = 0
        
        # Выпуклость
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        if hull_area > 0:
            solidity = area / hull_area
            features['solidity'] = solidity
        else:
            features['solidity'] = 0
        
        # Количество углов (аппроксимация полигоном)
        epsilon = 0.04 * perimeter
        approx = cv2.approxPolyDP(contour, epsilon, True)
        features['corners'] = len(approx)
        
        # Вертикальные линии (проекция на ось Y)
        vertical_projection = np.sum(binary, axis=0)
        peaks = self._find_peaks(vertical_projection)
        features['vertical_peaks'] = len(peaks)
        
        # Горизонтальные линии (проекция на ось X)
        horizontal_projection = np.sum(binary, axis=1)
        h_peaks = self._find_peaks(horizontal_projection)
        features['horizontal_peaks'] = len(h_peaks)
        
        return features
    
    def _find_peaks(self, projection: np.ndarray, threshold: float = 0.3) -> List[int]:
        """Находит пики в проекции (места концентрации пикселей)."""
        if len(projection) == 0:
            return []
        
        max_val = np.max(projection)
        if max_val == 0:
            return []
        
        threshold_val = max_val * threshold
        peaks = []
        
        in_peak = False
        peak_start = 0
        
        for i, val in enumerate(projection):
            if val > threshold_val and not in_peak:
                in_peak = True
                peak_start = i
            elif val <= threshold_val and in_peak:
                in_peak = False
                peaks.append((peak_start + i) // 2)
        
        return peaks
    
    def _match_features_to_rank(self, features: dict) -> Optional[str]:
        """Сопоставляет признаки с известными рангами."""
        
        # Туз (A) - обычно имеет:
        # - 2 вертикальных пика (две ноги)
        # - Треугольную форму вверху
        # - Горизонтальную перекладину (1 горизонтальный пик)
        if features.get('vertical_peaks', 0) >= 2:
            if features.get('aspect_ratio', 0) > 0.4 and features.get('aspect_ratio', 0) < 0.8:
                if features.get('corners', 0) >= 3:  # Треугольная форма
                    logger.debug(f"Detected A pattern: {features}")
                    return 'A'
        
        # Король (K) - обычно имеет:
        # - 1 вертикальный пик (основная вертикальная линия)
        # - Диагональные элементы (низкая выпуклость)
        if features.get('vertical_peaks', 0) == 1:
            if features.get('solidity', 1) < 0.7:  # Не выпуклая форма
                if features.get('corners', 0) >= 4:
                    logger.debug(f"Detected K pattern: {features}")
                    return 'K'
        
        # Дама (Q) - круглая форма:
        # - Высокая циркулярность
        # - Примерно квадратное соотношение сторон
        if features.get('circularity', 0) > 0.6:
            if 0.8 < features.get('aspect_ratio', 0) < 1.2:
                logger.debug(f"Detected Q pattern: {features}")
                return 'Q'
        
        # Валет (J) - крючок вверху:
        # - Небольшое количество вертикальных пиков
        # - Характерный изгиб
        if features.get('vertical_peaks', 0) <= 2:
            if features.get('solidity', 1) > 0.6 and features.get('solidity', 1) < 0.9:
                if features.get('aspect_ratio', 0) < 0.6:
                    logger.debug(f"Detected J pattern: {features}")
                    return 'J'
        
        # 10 (T) - две цифры рядом:
        # - 2 вертикальных пика
        # - Узкое соотношение сторон
        if features.get('vertical_peaks', 0) >= 2:
            if features.get('aspect_ratio', 0) > 1.2:  # Широкий символ
                logger.debug(f"Detected T (10) pattern: {features}")
                return 'T'
        
        return None
    
    def _analyze_edges(self, roi: np.ndarray) -> Optional[str]:
        """Анализ краев для определения ранга."""
        if len(roi.shape) == 3:
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi.copy()
        
        # Детектор Canny для поиска краев
        edges = cv2.Canny(gray, 50, 150)
        
        # Анализ распределения краев
        h, w = edges.shape
        
        # Разделяем на зоны
        left_zone = edges[:, :w//3]
        center_zone = edges[:, w//3:2*w//3]
        right_zone = edges[:, 2*w//3:]
        
        left_density = np.sum(left_zone) / left_zone.size
        center_density = np.sum(center_zone) / center_zone.size
        right_density = np.sum(right_zone) / right_zone.size
        
        # Если плотность краев только слева - возможно левая половина A
        if left_density > center_density * 1.5 and left_density > right_density * 1.5:
            # Проверяем вертикальные линии
            vertical_lines = self._detect_vertical_lines(edges)
            if vertical_lines >= 2:
                logger.debug("Detected left half of 'A' by edge analysis")
                return 'A'
        
        return None
    
    def _detect_vertical_lines(self, edges: np.ndarray) -> int:
        """Определяет количество вертикальных линий на изображении краев."""
        # Применяем преобразование Хафа для поиска линий
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=30, minLineLength=10, maxLineGap=5)
        
        if lines is None:
            return 0
        
        vertical_count = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Проверяем угол линии (вертикальная если угол близок к 90°)
            if x2 - x1 != 0:
                angle = abs(np.arctan((y2 - y1) / (x2 - x1)) * 180 / np.pi)
                if angle > 75:  # Близко к вертикали
                    vertical_count += 1
            else:
                vertical_count += 1  # Строго вертикальная
        
        return vertical_count
    
    def _analyze_symmetry(self, roi: np.ndarray) -> Optional[str]:
        """Анализ симметрии для определения ранга."""
        if len(roi.shape) == 3:
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi.copy()
        
        h, w = gray.shape
        
        # Проверяем вертикальную симметрию
        left_half = gray[:, :w//2]
        right_half = gray[:, w//2:]
        right_half_flipped = cv2.flip(right_half, 1)
        
        # Изменяем размер для сравнения
        min_width = min(left_half.shape[1], right_half_flipped.shape[1])
        left_resized = cv2.resize(left_half, (min_width, h))
        right_resized = cv2.resize(right_half_flipped, (min_width, h))
        
        # Вычисляем разницу
        diff = cv2.absdiff(left_resized, right_resized)
        symmetry_score = 1.0 - (np.mean(diff) / 255.0)
        
        # Высокая симметрия - возможно A, Q, или цифры
        if symmetry_score > 0.7:
            # Дополнительный анализ формы
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Соотношение заполненности верхней и нижней половин
            top_half = binary[:h//2, :]
            bottom_half = binary[h//2:, :]
            
            top_density = np.sum(top_half) / top_half.size
            bottom_density = np.sum(bottom_half) / bottom_half.size
            
            # Если верх плотнее - возможно A (треугольник вверху)
            if top_density > bottom_density * 1.3:
                logger.debug("Detected 'A' by symmetry (triangle on top)")
                return 'A'
        
        return None
    
    def enhance_partial_image(self, roi: np.ndarray) -> np.ndarray:
        """Улучшает частичное изображение для лучшего распознавания."""
        if len(roi.shape) == 3:
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi.copy()
        
        # Увеличиваем контрастность
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(2, 2))
        enhanced = clahe.apply(gray)
        
        # Морфологическое замыкание для заполнения пробелов
        kernel = np.ones((2, 2), np.uint8)
        closed = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel)
        
        # Увеличиваем размер
        h, w = closed.shape
        enlarged = cv2.resize(closed, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)
        
        return enlarged
    
    def is_partial_ace(self, roi: np.ndarray) -> bool:
        """Специальная проверка для частичного туза (левая половина выглядит как H)."""
        if roi is None or roi.size == 0:
            return False
        
        # Улучшаем изображение
        enhanced = self.enhance_partial_image(roi)
        
        # Проверяем признаки левой половины A:
        # 1. Две вертикальные линии
        # 2. Горизонтальная перекладина посередине
        # 3. Диагональ или наклон вверху
        
        rank = self.recognize_partial_rank(enhanced)
        return rank == 'A'