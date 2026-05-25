/* ==========================================
   chat.js — AI 智能客服对话组件
   ========================================== */

class ChatWidget {
  constructor() {
    this.widget = document.getElementById('chatWidget');
    this.toggle = document.getElementById('chatToggle');
    this.panel = document.getElementById('chatPanel');
    this.messages = document.getElementById('chatMessages');
    this.input = document.getElementById('chatInput');
    this.sendBtn = document.getElementById('chatSend');
    this.refreshBtn = document.getElementById('chatRefresh');

    this.isOpen = false;
    this.isLoading = false;
    this.history = []; // 对话历史

    this.bindEvents();
  }

  bindEvents() {
    this.toggle.addEventListener('click', () => this.toggleChat());
    this.sendBtn.addEventListener('click', () => this.sendMessage());
    this.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.sendMessage();
      }
    });
    this.refreshBtn.addEventListener('click', () => this.refreshIndex());
  }

  toggleChat() {
    this.isOpen = !this.isOpen;
    if (this.isOpen) {
      this.widget.classList.add('open');
      this.input.focus();
    } else {
      this.widget.classList.remove('open');
    }
  }

  async sendMessage() {
    const text = this.input.value.trim();
    if (!text || this.isLoading) return;

    this.input.value = '';
    this.isLoading = true;
    this.sendBtn.disabled = true;

    this.addMessage('user', text);
    this.history.push({ role: 'user', content: text });

    // 限制历史长度 (保留最近 20 条)
    if (this.history.length > 20) {
      this.history = this.history.slice(-20);
    }

    const typingBubble = this.addTypingIndicator();

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          history: this.history.slice(0, -1), // 不含当前消息
        }),
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      const botBubble = this.addMessage('bot', '');
      let fullText = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') continue;
            try {
              const parsed = JSON.parse(data);
              fullText += parsed.token || '';
              botBubble.querySelector('.bubble-content').textContent = fullText;
              this.scrollToBottom();
            } catch (e) {
              // 跳过解析失败的行
            }
          }
        }
      }

      if (fullText) {
        this.history.push({ role: 'assistant', content: fullText });
      }
    } catch (err) {
      this.addMessage('bot', '抱歉，服务暂时不可用，请稍后再试。');
      console.error('Chat error:', err);
    } finally {
      this.removeTypingIndicator(typingBubble);
      this.isLoading = false;
      this.sendBtn.disabled = false;
      this.input.focus();
    }
  }

  addMessage(type, text) {
    const div = document.createElement('div');
    div.className = `chat-bubble ${type}`;
    div.innerHTML = `<div class="bubble-content">${this.escapeHtml(text)}</div>`;
    this.messages.appendChild(div);
    this.scrollToBottom();
    return div;
  }

  addTypingIndicator() {
    const div = document.createElement('div');
    div.className = 'chat-bubble bot typing-bubble';
    div.innerHTML = '<div class="bubble-content"><div class="typing-indicator"><span></span><span></span><span></span></div></div>';
    this.messages.appendChild(div);
    this.scrollToBottom();
    return div;
  }

  removeTypingIndicator(el) {
    if (el && el.parentNode) {
      el.parentNode.removeChild(el);
    }
  }

  scrollToBottom() {
    this.messages.scrollTop = this.messages.scrollHeight;
  }

  async refreshIndex() {
    try {
      const res = await fetch('/api/chat/refresh', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'ok') {
        this.addMessage('bot', `资料库已刷新，已加载 ${data.files.length} 个文件（共 ${data.chunks} 个信息块）。您可以开始提问了。`);
      }
    } catch (err) {
      this.addMessage('bot', '资料刷新失败，请检查网络连接。');
    }
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// 页面加载后初始化聊天组件
document.addEventListener('DOMContentLoaded', () => {
  new ChatWidget();
});
