class StartupManager {
    constructor() {
        this.items = [];
        this.filteredItems = [];
        this.currentTypeFilter = 'all';
        this.currentStatusFilter = 'all';
        this.currentSearch = '';
        this.currentSort = 'name';
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadItems();
        this.loadStats();
    }

    bindEvents() {
        document.getElementById('refreshBtn').addEventListener('click', () => this.refreshAll());
        
        document.querySelectorAll('#typeFilters .filter-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('#typeFilters .filter-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                this.currentTypeFilter = e.target.dataset.type;
                this.renderItems();
            });
        });
        
        document.querySelectorAll('#statusFilters .filter-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('#statusFilters .filter-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                this.currentStatusFilter = e.target.dataset.status;
                this.renderItems();
            });
        });
        
        document.getElementById('searchInput').addEventListener('input', (e) => {
            this.currentSearch = e.target.value.toLowerCase();
            this.renderItems();
        });
        
        document.getElementById('sortSelect').addEventListener('change', (e) => {
            this.currentSort = e.target.value;
            this.renderItems();
        });
        
        document.getElementById('modalOverlay').addEventListener('click', () => this.closeModal());
        document.getElementById('modalClose').addEventListener('click', () => this.closeModal());
        
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModal();
            }
        });
    }

    async loadItems(refresh = false) {
        this.showLoading();
        
        try {
            const url = refresh ? '/api/items?refresh=true' : '/api/items';
            const response = await fetch(url);
            this.items = await response.json();
            this.renderItems();
            this.updateLastUpdated();
        } catch (error) {
            this.showError('加载启动项失败: ' + error.message);
        }
    }

    async loadStats() {
        try {
            const response = await fetch('/api/stats');
            const stats = await response.json();
            this.updateStats(stats);
        } catch (error) {
            console.error('Failed to load stats:', error);
        }
    }

    updateStats(stats) {
        document.getElementById('statTotal').textContent = stats.total || 0;
        document.getElementById('statRunning').textContent = stats.by_running?.running || 0;
        document.getElementById('statDisabled').textContent = stats.disabled || 0;
        document.getElementById('statHighRisk').textContent = stats.by_impact?.high || 0;
    }

    updateLastUpdated() {
        const now = new Date();
        const timeStr = now.toLocaleTimeString('zh-CN');
        document.getElementById('lastUpdated').textContent = `上次更新: ${timeStr}`;
    }

    applyFilters() {
        this.filteredItems = this.items.filter(item => {
            if (this.currentTypeFilter !== 'all' && item.type !== this.currentTypeFilter) {
                return false;
            }
            
            if (this.currentStatusFilter === 'running' && !item.running) {
                return false;
            }
            if (this.currentStatusFilter === 'stopped' && item.running) {
                return false;
            }
            if (this.currentStatusFilter === 'disabled' && !item.disabled) {
                return false;
            }
            
            if (this.currentSearch) {
                const searchText = this.currentSearch.toLowerCase();
                const searchFields = [
                    item.name,
                    item.source_app,
                    item.bundle_id,
                    item.executable_path,
                    item.description
                ].filter(Boolean).join(' ').toLowerCase();
                
                if (!searchFields.includes(searchText)) {
                    return false;
                }
            }
            
            return true;
        });
        
        this.sortItems();
    }

    sortItems() {
        const sortOrder = {
            'high': 3,
            'medium': 2,
            'low': 1
        };
        
        this.filteredItems.sort((a, b) => {
            switch (this.currentSort) {
                case 'name':
                    return a.name.localeCompare(b.name);
                case 'cpu':
                    return b.cpu_percent - a.cpu_percent;
                case 'memory':
                    return b.memory_mb - a.memory_mb;
                case 'impact':
                    return sortOrder[b.impact_level] - sortOrder[a.impact_level];
                case 'type':
                    return a.type.localeCompare(b.type);
                default:
                    return 0;
            }
        });
    }

    renderItems() {
        this.applyFilters();
        
        const container = document.getElementById('itemsList');
        
        if (this.filteredItems.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="8" x2="12" y2="12"></line>
                        <line x1="12" y1="16" x2="12.01" y2="16"></line>
                    </svg>
                    <h3>没有找到启动项</h3>
                    <p>尝试调整筛选条件或刷新页面</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = this.filteredItems.map(item => this.renderItemCard(item)).join('');
        
        container.querySelectorAll('.item-card').forEach(card => {
            card.addEventListener('click', (e) => {
                if (!e.target.closest('.btn')) {
                    const itemId = card.dataset.id;
                    this.showItemDetail(itemId);
                }
            });
        });
        
        container.querySelectorAll('.btn-disable').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const itemId = btn.dataset.id;
                this.disableItem(itemId);
            });
        });
        
        container.querySelectorAll('.btn-enable').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const itemId = btn.dataset.id;
                this.enableItem(itemId);
            });
        });
    }

    renderItemCard(item) {
        const sigClass = this.getSignatureClass(item.signature_status);
        const sigIcon = this.getSignatureIcon(item.signature_status);
        
        return `
            <div class="item-card ${item.disabled ? 'disabled' : ''}" data-id="${item.id}">
                <div class="item-header">
                    <div class="item-main">
                        <div class="item-title-row">
                            <span class="item-name">${this.escapeHtml(item.name)}</span>
                            <div class="item-badges">
                                <span class="badge badge-type ${item.type}">
                                    ${item.type_display}
                                </span>
                                ${item.running ? 
                                    '<span class="badge badge-running"><svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="6"></circle></svg>运行中</span>' : 
                                    '<span class="badge badge-stopped"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="6" width="12" height="12" rx="2"></rect></svg>已停止</span>'
                                }
                                <span class="badge ${sigClass}">
                                    ${sigIcon}${item.signature_display}
                                </span>
                                <span class="badge badge-impact-${item.impact_level}">
                                    ${item.impact_level === 'high' ? '高' : item.impact_level === 'medium' ? '中' : '低'}影响
                                </span>
                            </div>
                        </div>
                        <div class="item-meta">
                            ${item.source_app ? `
                                <span class="item-meta-item">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                                    </svg>
                                    <span class="item-source">来源: ${this.escapeHtml(item.source_app)}</span>
                                </span>
                            ` : ''}
                            ${item.pid ? `
                                <span class="item-meta-item">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                        <circle cx="12" cy="12" r="10"></circle>
                                        <polyline points="12 6 12 12 16 14"></polyline>
                                    </svg>
                                    PID: ${item.pid}
                                </span>
                            ` : ''}
                            ${item.keep_alive ? `
                                <span class="item-meta-item">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                        <polyline points="20 12 20 22 4 22 4 12"></polyline>
                                        <rect x="2" y="7" width="20" height="5"></rect>
                                        <line x1="12" y1="22" x2="12" y2="7"></line>
                                        <path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"></path>
                                        <path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"></path>
                                    </svg>
                                    持续运行
                                </span>
                            ` : ''}
                        </div>
                    </div>
                    <div class="item-resources">
                        <div class="resource-item">
                            <div class="resource-label">CPU</div>
                            <div class="resource-value cpu">${item.cpu_percent}%</div>
                        </div>
                        <div class="resource-item">
                            <div class="resource-label">内存</div>
                            <div class="resource-value memory">${item.memory_mb} MB</div>
                        </div>
                    </div>
                </div>
                <div class="item-actions">
                    ${item.disabled ? `
                        <button class="btn btn-success btn-enable" data-id="${item.id}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polygon points="5 3 19 12 5 21 5 3"></polygon>
                            </svg>
                            启用
                        </button>
                    ` : `
                        <button class="btn btn-danger btn-disable" data-id="${item.id}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="6" y="6" width="12" height="12" rx="2" ry="2"></rect>
                            </svg>
                            禁用
                        </button>
                    `}
                    <button class="btn btn-secondary" onclick="event.stopPropagation(); app.showItemDetail('${item.id}')">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"></circle>
                            <line x1="12" y1="16" x2="12" y2="12"></line>
                            <line x1="12" y1="8" x2="12.01" y2="8"></line>
                        </svg>
                        详情
                    </button>
                </div>
            </div>
        `;
    }

    getSignatureClass(status) {
        const classes = {
            'Valid': 'badge-sig-valid',
            'Apple Signed': 'badge-sig-apple',
            'Developer Signed': 'badge-sig-developer',
            'Not Signed': 'badge-sig-unsigned',
            'Invalid': 'badge-sig-invalid',
            'Unknown': 'badge-sig-unsigned'
        };
        return classes[status] || 'badge-sig-unsigned';
    }

    getSignatureIcon(status) {
        if (status === 'Valid' || status === 'Apple Signed' || status === 'Developer Signed') {
            return '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"></path></svg>';
        } else if (status === 'Not Signed') {
            return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>';
        } else {
            return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"></line></svg>';
        }
    }

    async showItemDetail(itemId) {
        const item = this.items.find(i => i.id === itemId);
        if (!item) return;
        
        document.getElementById('modalTitle').textContent = item.name;
        document.getElementById('modalBody').innerHTML = this.renderItemDetail(item);
        document.getElementById('detailModal').classList.add('active');
        
        const modalBody = document.getElementById('modalBody');
        
        const disableBtn = modalBody.querySelector('.btn-disable');
        if (disableBtn) {
            disableBtn.addEventListener('click', () => this.disableItem(itemId));
        }
        
        const enableBtn = modalBody.querySelector('.btn-enable');
        if (enableBtn) {
            enableBtn.addEventListener('click', () => this.enableItem(itemId));
        }
        
        const refreshBtn = modalBody.querySelector('.btn-refresh');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.refreshItemProcess(itemId));
        }
    }

    renderItemDetail(item) {
        return `
            <div class="detail-section">
                <h4>基本信息</h4>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">类型</span>
                        <span class="detail-value">${item.type_display}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">状态</span>
                        <span class="detail-value ${item.running ? 'status-running' : 'status-stopped'}">
                            ${item.running ? '运行中' : '已停止'}
                            ${item.disabled ? ' (已禁用)' : ''}
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Bundle ID</span>
                        <span class="detail-value">${this.escapeHtml(item.bundle_id || '-')}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">来源App</span>
                        <span class="detail-value">${this.escapeHtml(item.source_app || '-')}</span>
                    </div>
                    ${item.pid ? `
                        <div class="detail-item">
                            <span class="detail-label">进程ID</span>
                            <span class="detail-value">${item.pid}</span>
                        </div>
                    ` : ''}
                    <div class="detail-item full-width">
                        <span class="detail-label">可执行文件路径</span>
                        <span class="detail-value path">${this.escapeHtml(item.executable_path || '-')}</span>
                    </div>
                    ${item.plist_path ? `
                        <div class="detail-item full-width">
                            <span class="detail-label">Plist 路径</span>
                            <span class="detail-value path">${this.escapeHtml(item.plist_path)}</span>
                        </div>
                    ` : ''}
                </div>
            </div>
            
            <div class="detail-section">
                <h4>资源占用</h4>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">CPU 使用率</span>
                        <span class="detail-value" style="color: var(--warning); font-size: 24px; font-weight: 700;">${item.cpu_percent}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">内存占用</span>
                        <span class="detail-value" style="color: var(--info); font-size: 24px; font-weight: 700;">${item.memory_mb} MB</span>
                    </div>
                </div>
            </div>
            
            <div class="detail-section">
                <h4>签名信息</h4>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">签名状态</span>
                        <span class="detail-value">${item.signature_display}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">签名机构</span>
                        <span class="detail-value">${this.escapeHtml(item.signing_authority || '-')}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">团队标识符</span>
                        <span class="detail-value">${this.escapeHtml(item.team_identifier || '-')}</span>
                    </div>
                    ${item.signature_details ? `
                        <div class="detail-item full-width">
                            <span class="detail-label">签名详情</span>
                            <span class="detail-value">${this.escapeHtml(item.signature_details)}</span>
                        </div>
                    ` : ''}
                </div>
            </div>
            
            <div class="detail-section">
                <h4>启动配置</h4>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">加载时运行</span>
                        <span class="detail-value">${item.run_at_load ? '是' : '否'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">保持运行</span>
                        <span class="detail-value">${item.keep_alive ? '是' : '否'}</span>
                    </div>
                    ${item.start_interval ? `
                        <div class="detail-item">
                            <span class="detail-label">运行间隔</span>
                            <span class="detail-value">每 ${item.start_interval} 秒</span>
                        </div>
                    ` : ''}
                    ${item.watch_paths && item.watch_paths.length > 0 ? `
                        <div class="detail-item full-width">
                            <span class="detail-label">监视路径 (${item.watch_paths.length})</span>
                            <span class="detail-value path">${item.watch_paths.map(p => this.escapeHtml(p)).join('<br>')}</span>
                        </div>
                    ` : ''}
                    ${item.program_arguments && item.program_arguments.length > 0 ? `
                        <div class="detail-item full-width">
                            <span class="detail-label">程序参数 (${item.program_arguments.length})</span>
                            <span class="detail-value path">${item.program_arguments.map(p => this.escapeHtml(p)).join(' ')}</span>
                        </div>
                    ` : ''}
                </div>
            </div>
            
            <div class="detail-section">
                <h4>影响说明</h4>
                <div class="impact-card ${item.impact_level}">
                    <h5>
                        影响等级
                        <span class="impact-badge">${item.impact_level === 'high' ? '高' : item.impact_level === 'medium' ? '中' : '低'}</span>
                    </h5>
                    <p>${this.escapeHtml(item.impact_description)}</p>
                </div>
            </div>
            
            ${item.dependencies && item.dependencies.length > 0 ? `
                <div class="detail-section">
                    <h4>依赖项</h4>
                    <div class="detail-grid">
                        <div class="detail-item full-width">
                            <span class="detail-value path">${item.dependencies.map(d => this.escapeHtml(d)).join('<br>')}</span>
                        </div>
                    </div>
                </div>
            ` : ''}
            
            <div class="detail-actions">
                <button class="btn btn-secondary btn-refresh">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="23 4 23 10 17 10"></polyline>
                        <polyline points="1 20 1 14 7 14"></polyline>
                        <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                    </svg>
                    刷新资源
                </button>
                ${item.disabled ? `
                    <button class="btn btn-success btn-enable">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polygon points="5 3 19 12 5 21 5 3"></polygon>
                        </svg>
                        启用启动项
                    </button>
                ` : `
                    <button class="btn btn-danger btn-disable">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <rect x="6" y="6" width="12" height="12" rx="2" ry="2"></rect>
                        </svg>
                        禁用启动项
                    </button>
                `}
            </div>
        `;
    }

    closeModal() {
        document.getElementById('detailModal').classList.remove('active');
    }

    async disableItem(itemId) {
        const item = this.items.find(i => i.id === itemId);
        if (!item) return;
        
        if (!confirm(`确定要禁用 "${item.name}" 吗？\n\n${item.impact_description}`)) {
            return;
        }
        
        try {
            const response = await fetch(`/api/items/${itemId}/disable`, {
                method: 'POST'
            });
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess(result.message);
                await this.refreshAll();
            } else {
                this.showError(result.message);
            }
        } catch (error) {
            this.showError('禁用失败: ' + error.message);
        }
    }

    async enableItem(itemId) {
        const item = this.items.find(i => i.id === itemId);
        if (!item) return;
        
        if (!confirm(`确定要启用 "${item.name}" 吗？`)) {
            return;
        }
        
        try {
            const response = await fetch(`/api/items/${itemId}/enable`, {
                method: 'POST'
            });
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess(result.message);
                await this.refreshAll();
            } else {
                this.showError(result.message);
            }
        } catch (error) {
            this.showError('启用失败: ' + error.message);
        }
    }

    async refreshItemProcess(itemId) {
        try {
            const response = await fetch(`/api/items/${itemId}/refresh`, {
                method: 'POST'
            });
            const updatedItem = await response.json();
            
            const index = this.items.findIndex(i => i.id === itemId);
            if (index !== -1) {
                this.items[index] = updatedItem;
            }
            
            this.showItemDetail(itemId);
            this.renderItems();
            this.showSuccess('资源信息已更新');
        } catch (error) {
            this.showError('刷新失败: ' + error.message);
        }
    }

    async refreshAll() {
        await Promise.all([
            this.loadItems(true),
            this.loadStats()
        ]);
        this.showSuccess('已刷新所有启动项');
    }

    showLoading() {
        document.getElementById('itemsList').innerHTML = `
            <div class="loading">
                <div class="spinner"></div>
                <p>正在扫描系统启动项...</p>
            </div>
        `;
    }

    showSuccess(message) {
        this.showToast(message, 'success');
    }

    showError(message) {
        this.showToast(message, 'error');
    }

    showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast show ${type}`;
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    }

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

const app = new StartupManager();
