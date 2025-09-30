"""
Адаптивная стратегия покерного бота с возможностью блефа
Для Texas Hold'em No-Limit (NLHE)
"""

import random
from typing import Dict, List, Tuple, Optional
from enum import Enum

from .hand_evaluator import HandEvaluator
from ..vision.game_parser import GameState
from ..vision.image_processing import Card


class Action(Enum):
    FOLD = "fold"
    CALL = "call"
    RAISE = "raise"
    CHECK = "check"
    ALL_IN = "all_in"


class StrategyEngine:
    """Движок стратегии покера с адаптацией и блефом"""
    
    def __init__(self):
        self.hand_evaluator = HandEvaluator()
        self.aggression_factor = 0.6  # 0-1, где 1 = максимальная агрессия
        self.bluff_frequency = 0.15   # Частота блефа
        self.opponent_stats = {}      # Статистика по оппонентам
        
        # Диапазоны рук для различных позиций
        self.position_ranges = {
            'UTG': 0.12,    # Тайтовый диапазон
            'MP': 0.18,
            'CO': 0.25,
            'BTN': 0.35,    # Широкий диапазон
            'SB': 0.30,
            'BB': 0.20      # Защита блайнда
        }
    
    def decide_action(self, game_state: GameState) -> Tuple[Action, float]:
        """
        Принимает решение о действии на основе текущего состояния игры
        
        Returns:
            Tuple[Action, float]: Действие и размер ставки (если применимо)
        """
        if not game_state.is_my_turn or not game_state.my_cards:
            return Action.FOLD, 0.0
        
        # Анализируем текущую ситуацию
        analysis = self._analyze_situation(game_state)
        
        # Определяем силу руки
        hand_strength = self._evaluate_hand_strength(game_state)
        
        # Рассчитываем эквити
        equity = self._calculate_equity(game_state)
        
        # Анализируем оппонентов
        opponent_analysis = self._analyze_opponents(game_state)
        
        # Принимаем решение
        action, bet_size = self._make_decision(
            game_state, analysis, hand_strength, equity, opponent_analysis
        )
        
        return action, bet_size
    
    def _analyze_situation(self, game_state: GameState) -> Dict:
        """Анализирует текущую игровую ситуацию"""
        analysis = {
            'pot_odds': self._calculate_pot_odds(game_state),
            'position_strength': self._get_position_strength(game_state.my_position),
            'street': game_state.street,
            'num_opponents': len([opp for opp in game_state.opponents if opp.get('stack', 0) > 0]),
            'stack_to_pot_ratio': game_state.my_stack / max(game_state.pot_size, 1),
            'aggression_opportunity': self._detect_aggression_opportunity(game_state)
        }
        return analysis
    
    def _evaluate_hand_strength(self, game_state: GameState) -> Dict:
        """Оценивает силу текущей руки"""
        if not game_state.my_cards:
            return {'strength': 0.0, 'type': 'unknown'}
        
        all_cards = game_state.my_cards + game_state.community_cards
        
        if len(all_cards) >= 5:
            hand_type, hand_score = self.hand_evaluator.evaluate_hand(all_cards)
            strength = self._normalize_hand_strength(hand_score, hand_type)
        else:
            # Префлоп или ранние стадии - оценка по карманным картам
            strength = self._evaluate_preflop_strength(game_state.my_cards)
            hand_type = 'pocket_cards'
        
        return {
            'strength': strength,
            'type': hand_type,
            'raw_score': hand_score if len(all_cards) >= 5 else 0
        }
    
    def _calculate_equity(self, game_state: GameState) -> float:
        """Рассчитывает эквити руки"""
        if not game_state.my_cards:
            return 0.0
        
        num_opponents = len([opp for opp in game_state.opponents if opp.get('is_active', False)])
        if num_opponents == 0:
            return 1.0
        
        return self.hand_evaluator.calculate_equity(
            game_state.my_cards,
            game_state.community_cards,
            num_opponents,
            num_simulations=500  # Быстрые расчеты для реального времени
        )
    
    def _analyze_opponents(self, game_state: GameState) -> Dict:
        """Анализирует поведение оппонентов"""
        active_opponents = [opp for opp in game_state.opponents if opp.get('is_active', False)]
        
        analysis = {
            'total_opponents': len(active_opponents),
            'aggressive_opponents': 0,
            'tight_opponents': 0,
            'loose_opponents': 0,
            'betting_pattern': 'unknown'
        }
        
        # В реальной реализации здесь был бы анализ истории игр
        # Пока используем базовые предположения
        
        return analysis
    
    def _make_decision(self, game_state: GameState, analysis: Dict, 
                      hand_strength: Dict, equity: float, opponent_analysis: Dict) -> Tuple[Action, float]:
        """Принимает финальное решение"""
        
        # Базовые правила для принятия решения
        strength = hand_strength['strength']
        pot_odds = analysis.get('pot_odds', 0)
        position_strength = analysis.get('position_strength', 0.5)
        
        # Определяем доступные действия
        available_actions = set(game_state.available_actions)
        
        # Логика принятия решений
        
        # 1. Очень сильная рука - ставим/повышаем
        if strength >= 0.8:
            if Action.RAISE.value in available_actions:
                bet_size = self._calculate_value_bet(game_state, strength)
                return Action.RAISE, bet_size
            elif Action.CALL.value in available_actions:
                return Action.CALL, game_state.current_bet_to_call
            elif Action.CHECK.value in available_actions:
                return Action.CHECK, 0.0
        
        # 2. Сильная рука - зависит от ситуации
        elif strength >= 0.6:
            if pot_odds > 0 and equity > pot_odds:
                if Action.CALL.value in available_actions:
                    return Action.CALL, game_state.current_bet_to_call
                elif Action.CHECK.value in available_actions:
                    return Action.CHECK, 0.0
            elif position_strength > 0.7 and Action.RAISE.value in available_actions:
                bet_size = self._calculate_value_bet(game_state, strength * 0.8)
                return Action.RAISE, bet_size
            elif Action.CHECK.value in available_actions:
                return Action.CHECK, 0.0
        
        # 3. Средняя рука - осторожная игра
        elif strength >= 0.4:
            if Action.CHECK.value in available_actions:
                return Action.CHECK, 0.0
            elif pot_odds > 0 and equity > pot_odds * 1.2:  # Требуем лучшие оддсы
                return Action.CALL, game_state.current_bet_to_call
            else:
                return Action.FOLD, 0.0
        
        # 4. Слабая рука - возможность блефа или фолд
        else:
            # Проверяем возможность блефа
            if self._should_bluff(game_state, analysis, opponent_analysis):
                if Action.RAISE.value in available_actions:
                    bet_size = self._calculate_bluff_bet(game_state)
                    return Action.RAISE, bet_size
            
            # Дешевый колл с дро
            if self._has_draw(game_state) and pot_odds > 0:
                outs_info = self.hand_evaluator.get_outs(game_state.my_cards, game_state.community_cards)
                if outs_info.get('total_outs', 0) >= 6:  # Хороший дро
                    implied_odds = pot_odds * 0.7  # Учитываем implied odds
                    if equity > implied_odds:
                        return Action.CALL, game_state.current_bet_to_call
            
            # Чек если возможно, иначе фолд
            if Action.CHECK.value in available_actions:
                return Action.CHECK, 0.0
            else:
                return Action.FOLD, 0.0
        
        # Fallback
        if Action.CHECK.value in available_actions:
            return Action.CHECK, 0.0
        else:
            return Action.FOLD, 0.0
    
    def _should_bluff(self, game_state: GameState, analysis: Dict, opponent_analysis: Dict) -> bool:
        """Определяет, стоит ли блефовать"""
        # Базовые условия для блефа
        if random.random() > self.bluff_frequency:
            return False
        
        # Не блефуем против множества оппонентов
        if opponent_analysis['total_opponents'] > 2:
            return False
        
        # Лучшие позиции для блефа
        position_strength = analysis.get('position_strength', 0)
        if position_strength < 0.5:
            return False
        
        # Размер стека должен позволять блеф
        if analysis.get('stack_to_pot_ratio', 0) < 3:
            return False
        
        # На ривере блефуем реже
        if game_state.street == 'river':
            return random.random() < 0.1
        
        return True
    
    def _has_draw(self, game_state: GameState) -> bool:
        """Проверяет наличие дро"""
        if len(game_state.community_cards) < 3:
            return False
        
        outs_info = self.hand_evaluator.get_outs(game_state.my_cards, game_state.community_cards)
        return outs_info.get('total_outs', 0) >= 4
    
    def _calculate_value_bet(self, game_state: GameState, strength: float) -> float:
        """Рассчитывает размер value-бета"""
        pot_size = game_state.pot_size
        
        # Базовый размер - 60-80% банка в зависимости от силы руки
        bet_ratio = 0.6 + (strength * 0.2)
        bet_size = pot_size * bet_ratio
        
        # Ограничиваем размер стеком
        max_bet = min(game_state.my_stack, game_state.max_raise)
        bet_size = min(bet_size, max_bet)
        
        # Минимальный рейз
        bet_size = max(bet_size, game_state.min_raise)
        
        return bet_size
    
    def _calculate_bluff_bet(self, game_state: GameState) -> float:
        """Рассчитывает размер блеф-бета"""
        pot_size = game_state.pot_size
        
        # Блеф обычно 40-70% банка
        bet_ratio = 0.4 + random.random() * 0.3
        bet_size = pot_size * bet_ratio
        
        # Ограничения
        max_bet = min(game_state.my_stack, game_state.max_raise)
        bet_size = min(bet_size, max_bet)
        bet_size = max(bet_size, game_state.min_raise)
        
        return bet_size
    
    def _calculate_pot_odds(self, game_state: GameState) -> float:
        """Рассчитывает пот-оддсы"""
        if game_state.current_bet_to_call <= 0:
            return 0.0
        
        total_pot = game_state.pot_size + game_state.current_bet_to_call
        return game_state.current_bet_to_call / total_pot
    
    def _get_position_strength(self, position: str) -> float:
        """Оценивает силу позиции (0-1)"""
        position_values = {
            'BTN': 1.0,
            'CO': 0.8,
            'MP': 0.6,
            'UTG': 0.3,
            'SB': 0.4,
            'BB': 0.5
        }
        return position_values.get(position, 0.5)
    
    def _detect_aggression_opportunity(self, game_state: GameState) -> bool:
        """Определяет возможности для агрессивной игры"""
        # Проверяем, есть ли слабые оппоненты
        # В реальной реализации анализировался бы их betting pattern
        return len(game_state.opponents) <= 3
    
    def _evaluate_preflop_strength(self, pocket_cards: List[Card]) -> float:
        """Оценивает силу карманных карт"""
        if len(pocket_cards) != 2:
            return 0.0
        
        card1, card2 = pocket_cards
        rank1, rank2 = card1.rank_value, card2.rank_value
        
        # Пары
        if rank1 == rank2:
            if rank1 >= 10:  # Пары от десяток
                return 0.8 + (rank1 - 10) * 0.05
            elif rank1 >= 7:  # Средние пары
                return 0.6 + (rank1 - 7) * 0.05
            else:  # Мелкие пары
                return 0.4 + rank1 * 0.02
        
        # Одномастные карты
        suited = card1.suit == card2.suit
        suited_bonus = 0.1 if suited else 0.0
        
        # Коннекторы
        gap = abs(rank1 - rank2)
        connector_bonus = 0.05 if gap <= 1 else (0.02 if gap <= 3 else 0.0)
        
        # Высокие карты
        high_rank = max(rank1, rank2)
        low_rank = min(rank1, rank2)
        
        if high_rank >= 12:  # A, K
            base_strength = 0.7 + (high_rank - 12) * 0.1
            if low_rank >= 10:  # AK, AQ, KQ
                base_strength += 0.1
        elif high_rank >= 10:  # Q, J, T
            base_strength = 0.5 + (high_rank - 10) * 0.05
        else:
            base_strength = 0.2 + high_rank * 0.02
        
        return min(0.95, base_strength + suited_bonus + connector_bonus)
    
    def _normalize_hand_strength(self, hand_score: int, hand_type: str) -> float:
        """Нормализует силу руки в диапазон 0-1"""
        type_base = {
            'royal_flush': 0.99,
            'straight_flush': 0.95,
            'four_kind': 0.90,
            'full_house': 0.85,
            'flush': 0.75,
            'straight': 0.65,
            'three_kind': 0.55,
            'two_pair': 0.45,
            'pair': 0.35,
            'high_card': 0.15
        }
        
        base_strength = type_base.get(hand_type, 0.1)
        
        # Небольшая корректировка на основе точного скора
        if hand_type in ['pair', 'two_pair', 'three_kind']:
            # Для этих рук важны кикеры
            score_bonus = min(0.1, (hand_score % 100000) / 1000000)
            base_strength += score_bonus
        
        return min(0.99, base_strength)