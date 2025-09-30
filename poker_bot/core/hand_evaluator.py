"""
Оценка покерных рук и расчет вероятностей
Для Texas Hold'em (5-карточные комбинации из 7 карт)
"""

import itertools
from typing import List, Tuple, Dict
from collections import Counter
import random

from ..vision.image_processing import Card


class HandEvaluator:
    """Оценщик покерных рук"""
    
    HAND_RANKINGS = {
        'royal_flush': 10,
        'straight_flush': 9,
        'four_kind': 8,
        'full_house': 7,
        'flush': 6,
        'straight': 5,
        'three_kind': 4,
        'two_pair': 3,
        'pair': 2,
        'high_card': 1
    }
    
    def __init__(self):
        self.deck = self._create_deck()
    
    def _create_deck(self) -> List[Card]:
        """Создает полную колоду карт"""
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        suits = ['s', 'h', 'd', 'c']
        return [Card(rank, suit) for rank in ranks for suit in suits]
    
    def evaluate_hand(self, cards: List[Card]) -> Tuple[str, int]:
        """Оценивает руку из 5-7 карт"""
        if len(cards) < 5:
            return 'incomplete', 0
        
        # Генерируем все возможные 5-картные комбинации
        best_hand = None
        best_score = 0
        best_type = 'high_card'
        
        for combo in itertools.combinations(cards, 5):
            hand_type, score = self._evaluate_5_cards(list(combo))
            if score > best_score:
                best_score = score
                best_type = hand_type
                best_hand = combo
        
        return best_type, best_score
    
    def _evaluate_5_cards(self, cards: List[Card]) -> Tuple[str, int]:
        """Оценивает руку из 5 карт"""
        ranks = [card.rank_value for card in cards]
        suits = [card.suit for card in cards]
        rank_counts = Counter(ranks)
        
        is_flush = len(set(suits)) == 1
        is_straight = self._is_straight(ranks)
        
        # Роял флеш
        if is_flush and is_straight and max(ranks) == 14 and min(ranks) == 10:
            return 'royal_flush', 1000000
        
        # Стрит флеш
        if is_flush and is_straight:
            return 'straight_flush', 900000 + max(ranks)
        
        # Каре
        if 4 in rank_counts.values():
            quad_rank = max(rank_counts, key=rank_counts.get)
            return 'four_kind', 800000 + quad_rank
        
        # Фулл хаус
        if 3 in rank_counts.values() and 2 in rank_counts.values():
            trip_rank = max(rank for rank, count in rank_counts.items() if count == 3)
            pair_rank = max(rank for rank, count in rank_counts.items() if count == 2)
            return 'full_house', 700000 + trip_rank * 100 + pair_rank
        
        # Флеш
        if is_flush:
            return 'flush', 600000 + sum(ranks)
        
        # Стрит
        if is_straight:
            return 'straight', 500000 + max(ranks)
        
        # Тройка
        if 3 in rank_counts.values():
            trip_rank = max(rank for rank, count in rank_counts.items() if count == 3)
            return 'three_kind', 400000 + trip_rank
        
        # Две пары
        pairs = [rank for rank, count in rank_counts.items() if count == 2]
        if len(pairs) == 2:
            high_pair = max(pairs)
            low_pair = min(pairs)
            kicker = max(rank for rank, count in rank_counts.items() if count == 1)
            return 'two_pair', 300000 + high_pair * 100 + low_pair * 10 + kicker
        
        # Пара
        if 2 in rank_counts.values():
            pair_rank = max(rank for rank, count in rank_counts.items() if count == 2)
            kickers = sorted([rank for rank, count in rank_counts.items() if count == 1], reverse=True)
            return 'pair', 200000 + pair_rank * 1000 + sum(kickers)
        
        # Старшая карта
        return 'high_card', max(ranks)
    
    def _is_straight(self, ranks: List[int]) -> bool:
        """Проверяет наличие стрита"""
        sorted_ranks = sorted(set(ranks))
        if len(sorted_ranks) != 5:
            return False
        
        # Обычный стрит
        if sorted_ranks[-1] - sorted_ranks[0] == 4:
            return True
        
        # Младший стрит (A-2-3-4-5)
        if sorted_ranks == [2, 3, 4, 5, 14]:
            return True
        
        return False
    
    def calculate_equity(self, my_cards: List[Card], community_cards: List[Card], 
                        num_opponents: int = 1, num_simulations: int = 1000) -> float:
        """Рассчитывает эквити руки методом Монте-Карло"""
        if len(my_cards) != 2:
            return 0.0
        
        wins = 0
        total_hands = 0
        
        # Карты, которые уже известны
        known_cards = set(my_cards + community_cards)
        available_cards = [card for card in self.deck if card not in known_cards]
        
        for _ in range(num_simulations):
            # Перемешиваем доступные карты
            random.shuffle(available_cards)
            
            # Раздаем карты оппонентам
            opponent_hands = []
            cards_used = 0
            for _ in range(num_opponents):
                opponent_hand = available_cards[cards_used:cards_used + 2]
                opponent_hands.append(opponent_hand)
                cards_used += 2
            
            # Доразъдаем общие карты
            remaining_community = 5 - len(community_cards)
            if remaining_community > 0:
                additional_community = available_cards[cards_used:cards_used + remaining_community]
                full_community = community_cards + additional_community
            else:
                full_community = community_cards
            
            # Оцениваем руки
            my_hand_type, my_score = self.evaluate_hand(my_cards + full_community)
            
            won = True
            for opponent_hand in opponent_hands:
                opp_hand_type, opp_score = self.evaluate_hand(opponent_hand + full_community)
                if opp_score >= my_score:
                    won = False
                    break
            
            if won:
                wins += 1
            total_hands += 1
        
        return wins / total_hands if total_hands > 0 else 0.0
    
    def get_outs(self, my_cards: List[Card], community_cards: List[Card]) -> Dict:
        """Подсчитывает ауты для улучшения руки"""
        if len(my_cards) != 2 or len(community_cards) not in [3, 4]:
            return {}
        
        known_cards = set(my_cards + community_cards)
        available_cards = [card for card in self.deck if card not in known_cards]
        
        current_hand_type, current_score = self.evaluate_hand(my_cards + community_cards)
        
        improving_cards = []
        for card in available_cards:
            test_community = community_cards + [card]
            if len(test_community) <= 5:
                new_hand_type, new_score = self.evaluate_hand(my_cards + test_community)
                if new_score > current_score:
                    improving_cards.append(card)
        
        # Группируем ауты по типам улучшений
        outs_by_type = {}
        for card in improving_cards:
            test_community = community_cards + [card]
            new_hand_type, _ = self.evaluate_hand(my_cards + test_community)
            if new_hand_type not in outs_by_type:
                outs_by_type[new_hand_type] = []
            outs_by_type[new_hand_type].append(card)
        
        return {
            'total_outs': len(improving_cards),
            'outs_by_type': outs_by_type,
            'pot_odds_needed': self._calculate_pot_odds(len(improving_cards), len(community_cards))
        }
    
    def _calculate_pot_odds(self, outs: int, street_cards: int) -> float:
        """Рассчитывает необходимые пот-оддсы"""
        if street_cards == 3:  # флоп
            cards_to_come = 2
            unseen_cards = 47
        elif street_cards == 4:  # терн
            cards_to_come = 1
            unseen_cards = 46
        else:
            return 0.0
        
        if cards_to_come == 2:
            # Формула для двух карт (флоп -> ривер)
            prob = 1 - ((unseen_cards - outs) / unseen_cards) * ((unseen_cards - outs - 1) / (unseen_cards - 1))
        else:
            # Формула для одной карты (терн -> ривер)
            prob = outs / unseen_cards
        
        if prob <= 0:
            return float('inf')
        
        return (1 - prob) / prob  # Пот-оддсы как соотношение