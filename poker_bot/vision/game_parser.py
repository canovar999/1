"""
Парсер игрового состояния - анализирует экран и извлекает всю информацию о текущей игре.
"""

import logging
from typing import Dict, List, Optional, Tuple
import time

from .screen_capture import ScreenCapture
from .image_processing import ImageProcessor, Card

logger = logging.getLogger(__name__)


class GameState:
    """Представление состояния покерной игры."""
    
    def __init__(self):
        self.timestamp = time.time()
        self.my_cards: List[Card] = []
        self.community_cards: List[Card] = []
        self.pot_size: float = 0.0
        self.my_stack: float = 0.0
        self.my_bet: float = 0.0
        self.current_bet_to_call: float = 0.0
        self.available_actions: List[str] = []
        self.opponents: List[Dict] = []
        self.my_position: str = ""
        self.dealer_position: int = 0
        self.street: str = "preflop"  # preflop, flop, turn, river
        self.is_my_turn: bool = False
        self.min_raise: float = 0.0
        self.max_raise: float = 0.0


class GameParser:
    """Парсер игрового состояния."""
    
    def __init__(self):
        self.screen_capture = ScreenCapture()
        self.image_processor = ImageProcessor()
        self.current_game_state = GameState()
        self.app_info = None
        self.game_regions = {}
        
    def initialize(self) -> bool:
        """
        Инициализирует парсер - находит покерное приложение и определяет области.
        
        Returns:
            True если инициализация успешна
        """
        try:
            # Определяем покерное приложение
            self.app_info = self.screen_capture.detect_poker_app()
            if not self.app_info:
                logger.error("Покерное приложение не найдено на экране")
                return False
            
            # Определяем игровые области
            self.game_regions = self.screen_capture.define_game_regions(self.app_info)
            self.screen_capture.game_regions = self.game_regions
            
            logger.info(f"Парсер инициализирован для {self.app_info['name']}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при инициализации парсера: {e}")
            return False
    
    def parse_game_state(self) -> GameState:
        """
        Парсит текущее состояние игры.
        
        Returns:
            Объект GameState с текущей информацией
        """
        if not self.app_info:
            logger.warning("Парсер не инициализирован")
            return self.current_game_state
        
        new_state = GameState()
        
        try:
            # Распознаем наши карты
            new_state.my_cards = self._parse_my_cards()
            
            # Распознаем общие карты
            new_state.community_cards = self._parse_community_cards()
            
            # Определяем улицу игры
            new_state.street = self._determine_street(new_state.community_cards)
            
            # Парсим размер банка
            new_state.pot_size = self._parse_pot_size()
            
            # Парсим информацию об оппонентах
            new_state.opponents = self._parse_opponents()
            
            # Парсим доступные действия
            new_state.available_actions, action_buttons = self._parse_available_actions()
            
            # Определяем, наш ли ход
            new_state.is_my_turn = self._is_my_turn(action_buttons)
            
            # Парсим информацию о ставках
            bet_info = self._parse_betting_info()
            new_state.current_bet_to_call = bet_info.get('to_call', 0.0)
            new_state.min_raise = bet_info.get('min_raise', 0.0)
            new_state.max_raise = bet_info.get('max_raise', 0.0)
            
            # Парсим наш стек и текущую ставку
            player_info = self._parse_my_info()
            new_state.my_stack = player_info.get('stack', 0.0)
            new_state.my_bet = player_info.get('bet', 0.0)
            
            # Определяем позицию
            new_state.my_position = self._determine_my_position(new_state.opponents)
            
            self.current_game_state = new_state
            logger.debug(f"Состояние игры обновлено: {self._state_summary(new_state)}")
            
        except Exception as e:
            logger.error(f"Ошибка при парсинге состояния игры: {e}")
        
        return self.current_game_state
    
    def _parse_my_cards(self) -> List[Card]:
        """Распознает наши карты."""
        if 'cards' not in self.game_regions:
            return []
        
        cards_image = self.screen_capture.capture_region('cards')
        if cards_image is None:
            return []
        
        cards = self.image_processor.recognize_cards(cards_image)
        logger.debug(f"Распознаны наши карты: {[str(card) for card in cards]}")
        
        return cards
    
    def _parse_community_cards(self) -> List[Card]:
        """Распознает общие карты."""
        if 'community_cards' not in self.game_regions:
            return []
        
        community_image = self.screen_capture.capture_region('community_cards')
        if community_image is None:
            return []
        
        cards = self.image_processor.recognize_cards(community_image)
        logger.debug(f"Распознаны общие карты: {[str(card) for card in cards]}")
        
        return cards
    
    def _determine_street(self, community_cards: List[Card]) -> str:
        """Определяет текущую улицу игры по количеству общих карт."""
        card_count = len(community_cards)
        
        if card_count == 0:
            return "preflop"
        elif card_count == 3:
            return "flop"
        elif card_count == 4:
            return "turn"
        elif card_count == 5:
            return "river"
        else:
            return "unknown"
    
    def _parse_pot_size(self) -> float:
        """Парсит размер банка."""
        if 'pot' not in self.game_regions:
            return 0.0
        
        pot_image = self.screen_capture.capture_region('pot')
        if pot_image is None:
            return 0.0
        
        pot_amount = self.image_processor.extract_pot_amount(pot_image)
        return pot_amount or 0.0
    
    def _parse_opponents(self) -> List[Dict]:
        """Парсит информацию об оппонентах."""
        if 'opponents' not in self.game_regions:
            return []
        
        opponents = []
        opponent_regions = self.game_regions['opponents']
        
        for i, region in enumerate(opponent_regions):
            # Захватываем область оппонента
            opponent_image = self.screen_capture.capture_screen(region)
            if opponent_image is None:
                continue
            
            # Извлекаем информацию об оппоненте
            opponent_info = self.image_processor.detect_opponent_info(opponent_image)
            opponent_info['position'] = i + 1  # Номер позиции
            
            # Добавляем только активных игроков
            if opponent_info.get('name') or opponent_info.get('stack', 0) > 0:
                opponents.append(opponent_info)
        
        return opponents
    
    def _parse_available_actions(self) -> Tuple[List[str], Dict]:
        """Парсит доступные действия."""
        if 'actions' not in self.game_regions:
            return [], {}
        
        actions_image = self.screen_capture.capture_region('actions')
        if actions_image is None:
            return [], {}
        
        # Определяем кнопки действий
        action_buttons = self.image_processor.detect_action_buttons(actions_image)
        
        # Извлекаем названия доступных действий
        available_actions = list(action_buttons.keys())
        
        return available_actions, action_buttons
    
    def _is_my_turn(self, action_buttons: Dict) -> bool:
        """Определяет, наш ли сейчас ход."""
        # Если есть доступные кнопки действий, то это наш ход
        return len(action_buttons) > 0
    
    def _parse_betting_info(self) -> Dict:
        """Парсит информацию о ставках."""
        betting_info = {
            'to_call': 0.0,
            'min_raise': 0.0,
            'max_raise': 0.0
        }
        
        if 'bet_sizes' not in self.game_regions:
            return betting_info
        
        bet_image = self.screen_capture.capture_region('bet_sizes')
        if bet_image is None:
            return betting_info
        
        # Распознаем текст в области ставок
        bet_text = self.image_processor.recognize_text(bet_image, 'numbers')
        
        # Парсим информацию о ставках из текста
        # Это зависит от конкретного приложения
        lines = bet_text.split('\n')
        for line in lines:
            line = line.lower().strip()
            if 'call' in line or 'колл' in line:
                amount = self._extract_amount_from_line(line)
                if amount:
                    betting_info['to_call'] = amount
            elif 'raise' in line or 'рейз' in line:
                amount = self._extract_amount_from_line(line)
                if amount:
                    betting_info['min_raise'] = amount
        
        return betting_info
    
    def _extract_amount_from_line(self, line: str) -> Optional[float]:
        """Извлекает сумму из строки текста."""
        import re
        numbers = re.findall(r'[\d,]+\.?\d*', line)
        if numbers:
            try:
                return float(numbers[0].replace(',', ''))
            except ValueError:
                pass
        return None
    
    def _parse_my_info(self) -> Dict:
        """Парсит информацию о нашем игроке."""
        # В большинстве приложений информация о нашем игроке 
        # находится в определенной области экрана
        my_info = {
            'stack': 0.0,
            'bet': 0.0
        }
        
        # Попытаемся найти нашу информацию среди игроков
        # или в специальной области для нашего игрока
        
        return my_info
    
    def _determine_my_position(self, opponents: List[Dict]) -> str:
        """Определяет нашу позицию за столом."""
        # Определение позиции зависит от количества игроков
        # и расположения дилера
        
        active_players = len([opp for opp in opponents if opp.get('stack', 0) > 0]) + 1
        
        position_names = {
            2: ['SB', 'BB'],
            3: ['BTN', 'SB', 'BB'],
            4: ['BTN', 'SB', 'BB', 'UTG'],
            5: ['BTN', 'SB', 'BB', 'UTG', 'MP'],
            6: ['BTN', 'SB', 'BB', 'UTG', 'MP', 'CO'],
            7: ['BTN', 'SB', 'BB', 'UTG', 'MP1', 'MP2', 'CO'],
            8: ['BTN', 'SB', 'BB', 'UTG', 'UTG+1', 'MP1', 'MP2', 'CO'],
            9: ['BTN', 'SB', 'BB', 'UTG', 'UTG+1', 'UTG+2', 'MP', 'MP+1', 'CO']
        }
        
        if active_players in position_names:
            # Для упрощения возвращаем случайную позицию
            # В реальной реализации нужно определять позицию по дилеру
            return position_names[active_players][0]
        
        return "UNKNOWN"
    
    def _state_summary(self, state: GameState) -> str:
        """Создает краткое описание состояния для логов."""
        summary = f"Street: {state.street}, "
        summary += f"Cards: {[str(c) for c in state.my_cards]}, "
        summary += f"Community: {[str(c) for c in state.community_cards]}, "
        summary += f"Pot: {state.pot_size}, "
        summary += f"To call: {state.current_bet_to_call}, "
        summary += f"My turn: {state.is_my_turn}, "
        summary += f"Actions: {state.available_actions}"
        return summary
    
    def save_debug_screenshot(self, filename: str = None):
        """Сохраняет отладочный скриншот с разметкой областей."""
        if not filename:
            filename = f"debug_game_state_{int(time.time())}.png"
        
        # Захватываем полный скриншот
        full_screenshot = self.screen_capture.capture_screen()
        
        # Добавляем аннотации областей
        annotations = []
        for region_name, region in self.game_regions.items():
            if isinstance(region, list):
                # Для массива областей (например, opponents)
                for i, r in enumerate(region):
                    annotations.append({
                        'type': 'rectangle',
                        'rect': r,
                        'color': (0, 255, 255)  # Желтый для оппонентов
                    })
                    annotations.append({
                        'type': 'text',
                        'position': (r[0], r[1] - 10),
                        'text': f"{region_name}_{i}",
                        'color': (0, 255, 255)
                    })
            else:
                # Для одиночных областей
                color = (0, 255, 0) if region_name == 'cards' else (255, 0, 0)
                annotations.append({
                    'type': 'rectangle',
                    'rect': region,
                    'color': color
                })
                annotations.append({
                    'type': 'text',
                    'position': (region[0], region[1] - 10),
                    'text': region_name,
                    'color': color
                })
        
        # Сохраняем изображение с аннотациями
        self.image_processor.save_debug_image(full_screenshot, filename, annotations)
    
    def get_game_state(self) -> GameState:
        """Возвращает текущее состояние игры."""
        return self.current_game_state
    
    def is_game_active(self) -> bool:
        """Проверяет, активна ли игра."""
        # Проверяем, что приложение все еще доступно
        if not self.app_info:
            return False
        
        # Можно добавить дополнительные проверки
        # например, наличие карт или активных кнопок
        
        return True