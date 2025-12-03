// ===================== 游戏状态管理 =====================
class GameClient {
    constructor() {
        this.gameId = 'default';
        this.currentPlayer = null;
        this.selectedCards = new Set();
        this.isPolling = true;
        this.init();
    }

    init() {
        console.log('🎮 游戏客户端初始化...');
        this.bindEvents();
        this.startPolling();
        this.showToast('游戏已加载完成！', 'success');
    }

    bindEvents() {
        // 开始游戏
        document.getElementById('start-game-btn').addEventListener('click', () => this.startGame());

        // 开始回合
        document.getElementById('start-round-btn').addEventListener('click', () => this.startRound());

        // 出牌
        document.getElementById('play-cards-btn').addEventListener('click', () => this.playCards());

        // 猜测
        document.getElementById('guess-true-btn').addEventListener('click', () => this.makeGuess('true'));
        document.getElementById('guess-false-btn').addEventListener('click', () => this.makeGuess('false'));

        // 俄罗斯轮盘赌
        document.getElementById('roulette-btn').addEventListener('click', () => this.executeRoulette());

        // 重新开始
        document.getElementById('restart-btn').addEventListener('click', () => this.startGame());

        // 出牌数量变化
        document.getElementById('card-count').addEventListener('change', () => this.updateCardSelection());

        // 声明数量变化
        document.getElementById('claim-count').addEventListener('input', (e) => {
            const max = parseInt(document.getElementById('card-count').value);
            if (parseInt(e.target.value) > max) {
                e.target.value = max;
                this.showToast(`最多只能声明${max}张目标牌`, 'warning');
            }
        });
    }

    async startGame() {
        try {
            this.showLoading('开始游戏中...');
            const response = await fetch('/api/game/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: this.gameId })
            });

            const data = await response.json();
            if (data.success) {
                this.showToast('🎉 游戏已开始！', 'success');
                await this.updateGameState();
                document.getElementById('start-round-btn').disabled = false;
                this.showControlSection('start-section');
            }
        } catch (error) {
            console.error('开始游戏失败:', error);
            this.showToast('❌ 开始游戏失败，请检查网络连接', 'error');
        } finally {
            this.hideLoading();
        }
    }

    async startRound() {
        try {
            this.showLoading('开始新回合...');
            const response = await fetch('/api/game/round/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: this.gameId })
            });

            const data = await response.json();
            if (data.success) {
                this.showToast(data.message, 'success');
                await this.updateGameState();
            }
        } catch (error) {
            console.error('开始回合失败:', error);
            this.showToast('❌ 开始回合失败', 'error');
        } finally {
            this.hideLoading();
        }
    }

    async updateGameState() {
        try {
            const response = await fetch(`/api/game/status/${this.gameId}`);
            const data = await response.json();

            if (data.success) {
                this.currentPlayer = data.current_player;
                this.updateUI(data);
                this.handleGameState(data);
            }
        } catch (error) {
            console.error('更新游戏状态失败:', error);
        }
    }

    updateUI(data) {
        // 更新状态栏
        document.getElementById('target-card').textContent = data.target_card || '等待开始';
        document.getElementById('current-player').textContent = data.current_player || '-';
        document.getElementById('current-action').textContent = this.getActionText(data.current_action);
        document.getElementById('discard-count').textContent = data.discard_count || 0;

        // 更新玩家指示器
        this.updateTurnIndicators(data.current_player);

        // 更新玩家手牌
        this.updatePlayerHands(data.players_hands);

        // 更新游戏状态
        if (data.game_over) {
            this.showGameOver(data);
        }
    }

    updatePlayerHands(hands) {
        if (!hands) return;

        for (const [player, cards] of Object.entries(hands)) {
            const playerId = player.replace('玩家', '');
            const handElement = document.getElementById(`hand-player${playerId}`);
            if (!handElement) continue;

            handElement.innerHTML = '';

            cards.forEach((card, index) => {
                const cardElement = document.createElement('div');
                cardElement.className = 'card';

                if (card.is_joker) {
                    cardElement.classList.add('joker');
                }

                if (card.display_name === '●') {
                    cardElement.classList.add('hidden');
                    cardElement.textContent = '●';
                } else {
                    cardElement.textContent = card.display_name;
                    cardElement.dataset.index = index;

                    // 添加点击事件（仅限当前玩家）
                    if (player === this.currentPlayer) {
                        cardElement.addEventListener('click', () => this.toggleCardSelection(index));
                    }
                }

                // 标记已选中的牌
                if (this.selectedCards.has(index)) {
                    cardElement.classList.add('selected');
                }

                handElement.appendChild(cardElement);
            });
        }
    }

    toggleCardSelection(index) {
        const maxSelect = parseInt(document.getElementById('card-count').value);

        if (this.selectedCards.has(index)) {
            this.selectedCards.delete(index);
        } else {
            if (this.selectedCards.size < maxSelect) {
                this.selectedCards.add(index);
            } else {
                this.showToast(`❌ 最多只能选择${maxSelect}张牌`, 'warning');
                return;
            }
        }

        this.updateCardSelection();
    }

    updateCardSelection() {
        const maxSelect = parseInt(document.getElementById('card-count').value);

        // 如果已选牌数超过新的限制，清除多余的选择
        if (this.selectedCards.size > maxSelect) {
            const toRemove = Array.from(this.selectedCards).slice(maxSelect);
            toRemove.forEach(index => this.selectedCards.delete(index));
        }

        // 更新UI
        document.querySelectorAll('.card:not(.hidden)').forEach(card => {
            const index = parseInt(card.dataset.index);
            if (this.selectedCards.has(index)) {
                card.classList.add('selected');
            } else {
                card.classList.remove('selected');
            }
        });

        // 更新声明数量的最大值
        const claimInput = document.getElementById('claim-count');
        claimInput.max = maxSelect;
        if (parseInt(claimInput.value) > maxSelect) {
            claimInput.value = maxSelect;
        }
    }

    async playCards() {
        if (this.selectedCards.size === 0) {
            this.showToast('⚠️ 请至少选择一张牌', 'warning');
            return;
        }

        const claimCount = parseInt(document.getElementById('claim-count').value);
        if (isNaN(claimCount) || claimCount < 0) {
            this.showToast('❌ 请输入有效的声明数量', 'error');
            return;
        }

        try {
            this.showLoading('出牌中...');
            const response = await fetch('/api/game/play', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    game_id: this.gameId,
                    player: this.currentPlayer,
                    card_indices: Array.from(this.selectedCards),
                    claim_count: claimCount
                })
            });

            const data = await response.json();
            if (data.success) {
                this.showToast('✅ 出牌成功！等待下家猜测...', 'success');
                this.selectedCards.clear();
                await this.updateGameState();
            } else {
                this.showToast(`❌ ${data.message}`, 'error');
            }
        } catch (error) {
            console.error('出牌失败:', error);
            this.showToast('❌ 出牌失败，请重试', 'error');
        } finally {
            this.hideLoading();
        }
    }

    async makeGuess(guess) {
        try {
            this.showLoading('提交猜测...');
            const response = await fetch('/api/game/guess', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    game_id: this.gameId,
                    player: this.currentPlayer,
                    guess: guess
                })
            });

            const data = await response.json();
            if (data.success) {
                this.showResult(data.guess_result);
                await this.updateGameState();
            } else {
                this.showToast(`❌ ${data.message}`, 'error');
            }
        } catch (error) {
            console.error('猜测失败:', error);
            this.showToast('❌ 猜测失败，请重试', 'error');
        } finally {
            this.hideLoading();
        }
    }

    showResult(result) {
        if (!result) return;

        const resultHtml = `
            <h4>🎯 开牌结果</h4>
            <p><strong>实际出牌：</strong>${result.played_cards.join(', ')}</p>
            <p><strong>实际目标牌数量：</strong>${result.actual_count}</p>
            <p><strong>玩家声明数量：</strong>${result.claim_count}</p>
            <p><strong>玩家说的是：</strong><span class="${result.is_true ? 'success' : 'error'}">${result.is_true ? '真的 ✅' : '假的 ❌'}</span></p>
            <p><strong>猜对者：</strong><span class="winner">${result.winner}</span></p>
            <p><strong>猜错者：</strong><span class="loser">${result.loser}</span></p>
        `;

        document.getElementById('result-content').innerHTML = resultHtml;
        this.showControlSection('result-section');

        // 添加样式
        const style = document.createElement('style');
        style.textContent = `
            .success { color: #4CAF50; font-weight: bold; }
            .error { color: #ff6b6b; font-weight: bold; }
            .winner { color: #4CAF50; font-weight: bold; }
            .loser { color: #ff6b6b; font-weight: bold; }
        `;
        document.head.appendChild(style);
    }

    async executeRoulette() {
        try {
            this.showLoading('执行俄罗斯轮盘赌...');
            const response = await fetch('/api/game/roulette', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: this.gameId })
            });

            const data = await response.json();
            if (data.success) {
                const result = data.result;
                if (result.result === 'dead') {
                    this.showGameOver({
                        winner: null,
                        loser: result.loser,
                        message: result.message
                    });
                } else {
                    this.showToast(`🎉 ${result.message}`, 'success');
                    await this.updateGameState();
                    this.showControlSection('start-section');
                }
            }
        } catch (error) {
            console.error('执行轮盘赌失败:', error);
            this.showToast('❌ 执行失败，请重试', 'error');
        } finally {
            this.hideLoading();
        }
    }

    showGameOver(data) {
        const content = `
            <h3>💥 游戏结束！</h3>
            <p>${data.message}</p>
            <p><strong>失败者：</strong>${data.loser}</p>
            <p>游戏将在3秒后自动重启...</p>
        `;

        document.getElementById('game-over-content').innerHTML = content;
        this.showControlSection('game-over-section');

        // 3秒后自动重启游戏
        setTimeout(() => {
            this.startGame();
        }, 3000);
    }

    updateTurnIndicators(currentPlayer) {
        // 移除所有激活状态
        document.querySelectorAll('.player-turn-indicator').forEach(indicator => {
            indicator.classList.remove('active');
        });

        document.querySelectorAll('.player-card').forEach(card => {
            card.classList.remove('active');
        });

        // 激活当前玩家
        if (currentPlayer) {
            const playerId = currentPlayer.replace('玩家', '');
            const indicator = document.getElementById(`turn-indicator-${playerId}`);
            const playerCard = document.getElementById(`player${playerId}`);

            if (indicator) indicator.classList.add('active');
            if (playerCard) playerCard.classList.add('active');
        }
    }

    getActionText(action) {
        const actions = {
            'waiting': '🕐 等待开始',
            'select_cards': '🎴 选择出牌',
            'guess': '🤔 猜测阶段',
            'roulette': '🔫 俄罗斯轮盘赌',
            'game_over': '💥 游戏结束'
        };
        return actions[action] || action || '等待';
    }

    showControlSection(sectionId) {
        // 隐藏所有控制区域
        document.querySelectorAll('.control-section').forEach(section => {
            section.style.display = 'none';
        });

        // 显示指定的控制区域
        const section = document.getElementById(sectionId);
        if (section) {
            section.style.display = 'block';
        }
    }

    startPolling() {
        setInterval(() => {
            if (this.isPolling) {
                this.updateGameState();
            }
        }, 3000); // 每3秒更新一次状态
    }

    showToast(message, type = 'info') {
        // 创建toast元素
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 24px;
            background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#ff6b6b' : '#2c3e50'};
            color: white;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            z-index: 1000;
            transform: translateX(150%);
            transition: transform 0.3s ease;
        `;

        document.body.appendChild(toast);

        // 显示toast
        setTimeout(() => {
            toast.style.transform = 'translateX(0)';
        }, 10);

        // 3秒后移除
        setTimeout(() => {
            toast.style.transform = 'translateX(150%)';
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
            }, 300);
        }, 3000);
    }

    showLoading(message) {
        let loader = document.getElementById('global-loader');
        if (!loader) {
            loader = document.createElement('div');
            loader.id = 'global-loader';
            loader.style.cssText = `
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0,0,0,0.7);
                display: flex;
                justify-content: center;
                align-items: center;
                z-index: 9999;
                color: white;
                font-size: 1.2rem;
            `;
            document.body.appendChild(loader);
        }

        loader.innerHTML = `
            <div style="text-align: center;">
                <div class="loading" style="
                    display: inline-block;
                    width: 40px;
                    height: 40px;
                    border: 4px solid rgba(255,255,255,0.3);
                    border-radius: 50%;
                    border-top-color: white;
                    animation: spin 1s linear infinite;
                    margin-bottom: 15px;
                "></div>
                <p>${message}</p>
            </div>
        `;

        // 添加动画样式
        const style = document.createElement('style');
        style.textContent = `
            @keyframes spin {
                to { transform: rotate(360deg); }
            }
        `;
        loader.appendChild(style);
    }

    hideLoading() {
        const loader = document.getElementById('global-loader');
        if (loader && loader.parentNode) {
            loader.parentNode.removeChild(loader);
        }
    }
}

// ===================== 初始化游戏 =====================
let gameClient;

document.addEventListener('DOMContentLoaded', () => {
    console.log('📱 页面加载完成，初始化游戏...');
    gameClient = new GameClient();

    // 添加一些初始化样式
    const initStyle = document.createElement('style');
    initStyle.textContent = `
        .card:hover {
            cursor: pointer;
        }

        .card.selected {
            box-shadow: 0 0 20px rgba(76, 175, 80, 0.7) !important;
        }

        .player-card.active {
            animation: glow 2s infinite alternate;
        }

        @keyframes glow {
            from { box-shadow: 0 0 10px rgba(76, 175, 80, 0.5); }
            to { box-shadow: 0 0 25px rgba(76, 175, 80, 0.8); }
        }
    `;
    document.head.appendChild(initStyle);
});

// ===================== 全局错误处理 =====================
window.addEventListener('error', (event) => {
    console.error('全局错误:', event.error);
    alert(`游戏发生错误：${event.message}\n请刷新页面重试`);
});

// 导出到全局，方便调试
window.GameClient = GameClient;
window.gameClient = gameClient;