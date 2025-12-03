from flask import Flask, render_template, jsonify, request, session
import random
import time
from flask_cors import CORS

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # 用于session加密
CORS(app)

# 游戏配置（与你的原代码保持一致）
CARD_CONFIG = {
    "A": 6,
    "Q": 6,
    "K": 6,
    "Joker": 2
}
TARGET_CARD_TYPES = ["A", "Q", "K"]
PLAYER_COUNT = 4
CARDS_PER_PLAYER = 5
REVOLVER_CHAMBERS = 6
REVOLVER_BULLET = 1


class CardGame:
    def __init__(self):
        self.players = [f"玩家{i + 1}" for i in range(PLAYER_COUNT)]
        self.reset_game()

    def reset_game(self):
        """重置游戏状态"""
        self.deck = self.create_card_deck()
        self.players_hands = self.deal_cards()
        self.discard_pile = []
        self.current_player_idx = 0
        self.target_card = None
        self.game_over = False
        self.winner = None
        self.loser = None
        self.round_started = False
        self.current_action = None
        self.played_cards = []
        self.claim_count = None
        self.guess_result = None

    def create_card_deck(self):
        """创建牌组"""
        deck = []
        for card_type, count in CARD_CONFIG.items():
            for _ in range(count):
                deck.append({
                    "type": card_type,
                    "display_name": card_type,
                    "is_joker": card_type == "Joker"
                })
        random.shuffle(deck)
        return deck

    def deal_cards(self):
        """发牌"""
        players_hands = {}
        for player in self.players:
            players_hands[player] = []

        # 轮流发牌
        for _ in range(CARDS_PER_PLAYER):
            for player in self.players:
                if self.deck:
                    players_hands[player].append(self.deck.pop(0))
        return players_hands

    def start_new_round(self):
        """开始新回合"""
        if not self.round_started:
            self.target_card = random.choice(TARGET_CARD_TYPES)
            self.round_started = True
            self.current_action = "select_cards"
            return True
        return False

    def play_cards(self, player_name, card_indices, claim_count):
        """玩家出牌"""
        if player_name != self.players[self.current_player_idx]:
            return False, "不是你的回合"

        # 取出选中的牌
        played_cards = []
        for idx in sorted(card_indices, reverse=True):
            if idx < len(self.players_hands[player_name]):
                card = self.players_hands[player_name].pop(idx)
                played_cards.append(card)
        played_cards.reverse()

        self.played_cards = played_cards
        self.claim_count = claim_count
        self.current_action = "guess"

        # 移到下一个玩家（下家）
        next_player_idx = (self.current_player_idx + 1) % PLAYER_COUNT
        self.current_player_idx = next_player_idx

        return True, "出牌成功"

    def make_guess(self, player_name, guess):
        """下家猜测"""
        current_player = self.players[(self.current_player_idx - 1) % PLAYER_COUNT]
        if player_name != self.players[self.current_player_idx]:
            return False, f"现在该{self.players[self.current_player_idx]}猜测"

        # 计算实际目标牌数量
        actual_count = 0
        for card in self.played_cards:
            if card["is_joker"] or card["type"] == self.target_card:
                actual_count += 1

        # 判断猜测结果
        is_true = (actual_count == self.claim_count)
        guess_correct = (guess == "true" and is_true) or (guess == "false" and not is_true)

        if guess_correct:
            self.winner = player_name
            self.loser = current_player
        else:
            self.winner = current_player
            self.loser = player_name

        self.guess_result = {
            "actual_count": actual_count,
            "claim_count": self.claim_count,
            "is_true": is_true,
            "winner": self.winner,
            "loser": self.loser,
            "played_cards": [c["display_name"] for c in self.played_cards]
        }

        self.current_action = "roulette"
        return True, "猜测完成"

    def execute_roulette(self):
        """执行俄罗斯轮盘赌"""
        chamber = random.randint(1, REVOLVER_CHAMBERS)
        is_dead = chamber <= REVOLVER_BULLET

        if is_dead:
            self.game_over = True
            return {"result": "dead", "message": f"{self.loser} 命中实弹，游戏结束！"}
        else:
            # 重置游戏，开始新的一轮
            self.reset_game()
            return {"result": "alive", "message": f"{self.loser} 幸运存活，游戏重新开始！"}


# 创建游戏实例
game_instances = {}


def get_game_instance(game_id):
    """获取或创建游戏实例"""
    if game_id not in game_instances:
        game_instances[game_id] = CardGame()
    return game_instances[game_id]


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/game/start', methods=['POST'])
def start_game():
    """开始新游戏"""
    game_id = request.json.get('game_id', 'default')
    game = get_game_instance(game_id)
    game.reset_game()
    return jsonify({
        "success": True,
        "players": game.players,
        "message": "游戏已开始"
    })


@app.route('/api/game/status/<game_id>')
def get_game_status(game_id):
    """获取游戏状态"""
    game = get_game_instance(game_id)
    current_player = game.players[game.current_player_idx]

    # 只显示当前玩家的手牌
    player_hand = {}
    for player in game.players:
        if player == current_player and game.round_started:
            player_hand[player] = [
                {"display_name": card["display_name"], "is_joker": card["is_joker"]}
                for card in game.players_hands[player]
            ]
        else:
            player_hand[player] = [
                {"display_name": "●", "is_joker": False}
                for _ in range(len(game.players_hands[player]))
            ]

    return jsonify({
        "success": True,
        "game_over": game.game_over,
        "target_card": game.target_card,
        "current_player": current_player,
        "current_action": game.current_action,
        "players_hands": player_hand,
        "discard_count": len(game.discard_pile),
        "winner": game.winner,
        "loser": game.loser,
        "guess_result": game.guess_result,
        "played_cards": [c["display_name"] for c in game.played_cards] if game.played_cards else []
    })


@app.route('/api/game/round/start', methods=['POST'])
def start_round():
    """开始新回合"""
    game_id = request.json.get('game_id', 'default')
    game = get_game_instance(game_id)

    if game.start_new_round():
        return jsonify({
            "success": True,
            "target_card": game.target_card,
            "message": f"新回合开始！目标牌：{game.target_card}"
        })
    else:
        return jsonify({
            "success": False,
            "message": "回合已开始"
        })


@app.route('/api/game/play', methods=['POST'])
def play_cards():
    """玩家出牌"""
    game_id = request.json.get('game_id', 'default')
    player_name = request.json.get('player')
    card_indices = request.json.get('card_indices', [])
    claim_count = request.json.get('claim_count', 0)

    game = get_game_instance(game_id)
    success, message = game.play_cards(player_name, card_indices, claim_count)

    return jsonify({
        "success": success,
        "message": message
    })


@app.route('/api/game/guess', methods=['POST'])
def guess():
    """下家猜测"""
    game_id = request.json.get('game_id', 'default')
    player_name = request.json.get('player')
    guess = request.json.get('guess')  # "true" or "false"

    game = get_game_instance(game_id)
    success, message = game.make_guess(player_name, guess)

    return jsonify({
        "success": success,
        "message": message,
        "guess_result": game.guess_result if success else None
    })


@app.route('/api/game/roulette', methods=['POST'])
def roulette():
    """执行俄罗斯轮盘赌"""
    game_id = request.json.get('game_id', 'default')
    game = get_game_instance(game_id)

    result = game.execute_roulette()
    return jsonify({
        "success": True,
        "result": result
    })


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)