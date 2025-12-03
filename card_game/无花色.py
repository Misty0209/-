import random
import time

# ===================== 核心配置 =====================
CARD_CONFIG = {
    "A": 6,
    "Q": 6,
    "K": 6,
    "Joker": 2
}
TARGET_CARD_TYPES = ["A", "Q", "K"]
PLAYER_COUNT = 4
CARDS_PER_PLAYER = 5
# 俄罗斯轮盘赌配置：6发弹巢，1发实弹 → 死亡概率1/6 ≈ 16.7%
REVOLVER_CHAMBERS = 6  # 弹巢总数
REVOLVER_BULLET = 1  # 实弹数量


# ===================== 牌组生成与洗牌 =====================
def create_card_deck():
    """生成20张无花色牌组"""
    deck = []
    for card_type, count in CARD_CONFIG.items():
        for _ in range(count):
            deck.append({
                "type": card_type,
                "display_name": card_type,
                "is_joker": True if card_type == "Joker" else False
            })
    random.shuffle(deck)
    return deck


def deal_cards_round_robin(deck):
    """轮流发牌（4玩家每人5张）"""
    total_needed = PLAYER_COUNT * CARDS_PER_PLAYER
    if len(deck) < total_needed:
        raise ValueError(f"牌组数量不足！需要{total_needed}张，仅剩余{len(deck)}张")

    players_hands = {f"玩家{i + 1}": [] for i in range(PLAYER_COUNT)}
    discard_pile = []

    # 轮流发牌：每轮给每个玩家发1张，共发5轮
    for round_idx in range(CARDS_PER_PLAYER):
        for player_idx in range(PLAYER_COUNT):
            player_name = f"玩家{player_idx + 1}"
            card = deck.pop(0)
            players_hands[player_name].append(card)

    return players_hands, deck, discard_pile


# ===================== 通用工具函数 =====================
def get_valid_input(prompt, valid_type=int, min_val=None, max_val=None):
    """通用输入校验函数"""
    while True:
        try:
            user_input = valid_type(input(prompt).strip())
            if min_val is not None and max_val is not None:
                if min_val <= user_input <= max_val:
                    return user_input
                else:
                    print(f"输入错误！请输入{min_val}-{max_val}之间的数值")
            else:
                return user_input
        except ValueError:
            print(f"输入错误！请输入有效的{valid_type.__name__}类型")


def get_valid_card_indices(prompt, total_cards, select_count):
    """一次性获取多张牌的序号（严格禁止重复+范围校验）"""
    while True:
        try:
            # 接收多个序号（用空格分隔）
            input_str = input(prompt).strip()
            indices = [int(x) for x in input_str.split()]

            # 1. 校验数量
            if len(indices) != select_count:
                print(f"❌ 输入错误！请恰好输入{select_count}个序号（用空格分隔），你输入了{len(indices)}个")
                continue

            # 2. 校验范围
            out_of_range = [idx for idx in indices if idx < 1 or idx > total_cards]
            if out_of_range:
                print(f"❌ 序号{out_of_range}超出范围！请输入1-{total_cards}之间的数")
                continue

            # 3. 校验重复（核心：禁止选相同序号）
            if len(indices) != len(set(indices)):
                # 找出重复的序号
                duplicate_indices = []
                seen = set()
                for idx in indices:
                    if idx in seen:
                        duplicate_indices.append(idx)
                    else:
                        seen.add(idx)
                print(f"❌ 禁止选择重复序号！你重复选择了序号{duplicate_indices}（如：2 2 是不允许的）")
                continue

            # 所有校验通过，转换为列表索引（减1）
            valid_indices = [idx - 1 for idx in indices]
            return valid_indices

        except ValueError:
            print("❌ 输入错误！请仅输入数字序号（用空格分隔，如：1 3 4）")


def russian_roulette(loser):
    """
    俄罗斯轮盘赌：概率死亡判定
    :param loser: 要开枪的玩家
    :return: True=玩家死亡，False=玩家存活
    """
    print(f"\n===== 🔫 {loser} 执行俄罗斯轮盘赌 =====")
    time.sleep(1)
    print("转动弹巢...")
    time.sleep(1.5)
    # 随机生成弹巢位置（1~6），命中实弹则死亡
    chamber = random.randint(1, REVOLVER_CHAMBERS)
    is_dead = chamber <= REVOLVER_BULLET

    if is_dead:
        print(f"💥 枪响！{loser} 命中实弹，游戏结束！")
        return True
    else:
        print(f"🔇 空枪！{loser} 幸运存活，游戏重新开始！")
        return False


def print_hands_with_hide(players_hands, current_player=None):
    """
    打印玩家手牌（仅显示当前玩家的手牌，其他玩家隐藏）
    :param players_hands: 所有玩家的手牌字典
    :param current_player: 当前操作的玩家（None=初始发牌，仅提示隐藏规则）
    """
    if current_player is None:
        print("\n===== 初始发牌结果（仅能看到自己的牌）=====")
    else:
        print("\n===== 当前手牌状态 =====")

    for player, cards in players_hands.items():
        if player == current_player:
            # 显示当前玩家的手牌（带序号）
            card_display = [f"{i + 1}.{c['display_name']}" for i, c in enumerate(cards)]
            print(f"{player}的牌：{card_display}")
        else:
            # 隐藏其他玩家的手牌（用●代替）
            hide_count = len(cards)
            hide_display = ["●"] * hide_count
            print(f"{player}的牌：{hide_display}")


# ===================== 游戏核心逻辑 =====================
def start_game_round(players_hands):
    """单轮游戏流程：指定目标牌→一次性出牌→猜真假→开枪惩罚"""
    # 1. 随机指定本轮目标牌
    target_card = random.choice(TARGET_CARD_TYPES)
    print(f"\n===== 新回合开始 =====\n本轮目标牌：{target_card}（Joker可当作任意牌）")
    time.sleep(1)

    # 2. 遍历玩家执行流程
    players = list(players_hands.keys())
    global discard_pile
    game_over = False

    for idx, current_player in enumerate(players):
        if game_over:
            break
        if not players_hands[current_player]:
            print(f"\n{current_player} 手牌为空，跳过本轮")
            continue

        # 打印手牌（仅显示当前玩家的牌）
        print_hands_with_hide(players_hands, current_player)

        print(f"\n----- {current_player} 回合 -----")
        # 2.1 选择出牌数量
        hand_count = len(players_hands[current_player])
        play_count = get_valid_input(
            f"{current_player}，请选择出牌数量（1-{min(3, hand_count)}）：",
            int, 1, min(3, hand_count)
        )

        # 2.2 一次性选择所有要出的牌（禁止重复序号）
        # 仅显示当前玩家的手牌（带序号）
        hand_display = [f"{i + 1}.{c['display_name']}" for i, c in enumerate(players_hands[current_player])]
        print(f"\n{current_player} 你的手牌：{hand_display}")
        card_indices = get_valid_card_indices(
            f"请输入{play_count}张要出的牌序号（用空格分隔，禁止重复，如：1 3 4）：",
            len(players_hands[current_player]),
            play_count
        )

        # 取出选中的牌（倒序删除避免索引错乱）
        played_cards = []
        for card_idx in sorted(card_indices, reverse=True):
            played_card = players_hands[current_player].pop(card_idx)
            played_cards.append(played_card)
        played_cards.reverse()  # 恢复原顺序展示

        # 2.3 声明出牌数量
        claim_count = get_valid_input(
            f"请声明你出了几张{target_card}（0-{play_count}）：",
            int, 0, play_count
        )
        print(f"{current_player} 声明：我出了 {claim_count} 张{target_card}（共{play_count}张牌，背面朝上）")

        # 2.4 下家猜测
        next_player = players[(idx + 1) % len(players)]
        print(f"\n----- {next_player} 猜测阶段 -----")
        # 下家仅能看到自己的牌
        hand_display_next = [f"{i + 1}.{c['display_name']}" for i, c in enumerate(players_hands[next_player])]
        print(f"{next_player} 你的手牌：{hand_display_next}")
        guess_choice = get_valid_input(
            f"{next_player}，你认为{current_player}说的是真的吗？（1=真/2=假）：",
            int, 1, 2
        )
        guess_result = "真" if guess_choice == 1 else "假"
        print(f"{next_player} 选择：认为{current_player}说的是{guess_result}")

        # 2.5 开牌判定+惩罚
        print("\n----- 开牌判定 -----")
        time.sleep(1)
        # 计算实际目标牌数量
        actual_count = 0
        for card in played_cards:
            if card["is_joker"] or card["type"] == target_card:
                actual_count += 1

        print(f"实际出牌：{[c['display_name'] for c in played_cards]}")
        print(f"实际{target_card}数量：{actual_count}（Joker计为{target_card}）")
        print(f"玩家声明数量：{claim_count}")

        # 判断胜负
        is_true = (actual_count == claim_count)
        if (guess_result == "真" and is_true) or (guess_result == "假" and not is_true):
            winner = next_player
            loser = current_player
        else:
            winner = current_player
            loser = next_player

        print(f"\n判定结果：{'玩家说的是真的' if is_true else '玩家撒谎了'}")
        print(f"{winner} 猜对了！{loser} 需要执行俄罗斯轮盘赌！")

        # 2.6 执行俄罗斯轮盘赌
        is_dead = russian_roulette(loser)
        if is_dead:
            game_over = True
            break  # 玩家死亡，游戏结束
        else:
            # 玩家存活，重置游戏（重新发牌+重启回合）
            print("\n===== 重置游戏 =====")
            global deck
            deck = create_card_deck()
            players_hands, remaining_deck, discard_pile = deal_cards_round_robin(deck)
            # 重新打印初始手牌（隐藏其他玩家）
            print_hands_with_hide(players_hands)
            # 重启回合（跳出当前循环，重新开始）
            start_game_round(players_hands)
            game_over = True  # 重置后终止当前循环
            break

        # 放入弃牌堆
        discard_pile.extend(played_cards)
        print(f"本轮出牌已放入弃牌堆，弃牌堆总数：{len(discard_pile)}")


# ===================== 主程序 =====================
if __name__ == "__main__":
    print("===== 俄罗斯赌盘扑克游戏启动 =====")
    print("🎯 游戏规则：仅能看到自己的手牌，其他玩家手牌隐藏！")
    try:
        deck = create_card_deck()
        players_hands, remaining_deck, discard_pile = deal_cards_round_robin(deck)

        # 打印初始手牌（隐藏其他玩家）
        print_hands_with_hide(players_hands)

        # 启动游戏
        start_game_round(players_hands)

        # 最终状态（仅游戏未结束时打印）
        if 'game_over' in locals() and not locals()['game_over']:
            print("\n===== 本回合结束 =====")
            print_hands_with_hide(players_hands)
            print(f"弃牌堆总数：{len(discard_pile)}")

    except ValueError as e:
        print(f"游戏启动失败：{e}")