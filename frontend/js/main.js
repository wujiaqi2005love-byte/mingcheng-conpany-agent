/* ==========================================
   main.js — 页面交互逻辑
   ========================================== */

// === 滚动渐入动画 (Intersection Observer) ===
const observerOptions = {
  root: null,
  rootMargin: '0px 0px -60px 0px',
  threshold: 0.1,
};

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible');
    }
  });
}, observerOptions);

document.querySelectorAll('.fade-up').forEach((el) => observer.observe(el));

// === 导航栏滚动效果 ===
const navbar = document.getElementById('navbar');
let lastScroll = 0;

window.addEventListener('scroll', () => {
  const currentScroll = window.pageYOffset;

  // 添加/移除导航栏阴影
  if (currentScroll > 10) {
    navbar.style.boxShadow = '0 1px 3px rgba(0,0,0,0.08)';
  } else {
    navbar.style.boxShadow = 'none';
  }

  lastScroll = currentScroll;
});

// === 平滑导航锚点 ===
document.querySelectorAll('[data-nav]').forEach((link) => {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const target = document.querySelector(link.getAttribute('href'));
    if (target) {
      const offset = navbar.offsetHeight + 20;
      const top = target.getBoundingClientRect().top + window.pageYOffset - offset;
      window.scrollTo({ top, behavior: 'smooth' });
    }
  });
});

// === 产品动态加载 ===
async function loadProducts() {
  const grid = document.getElementById('productsGrid');
  if (!grid) return;

  // 产品图标 SVG 映射
  const iconSvgs = {
    card: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><rect x="4" y="6" width="20" height="14" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M4 10h20" stroke="currentColor" stroke-width="1.5"/></svg>',
    book: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M6 4h12a2 2 0 012 2v16a2 2 0 01-2 2H6a2 2 0 01-2-2V6a2 2 0 012-2z" stroke="currentColor" stroke-width="1.5"/><path d="M4 20h16M10 4v16" stroke="currentColor" stroke-width="1.5"/></svg>',
    box: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M4 8l10-4 10 4v12l-10 4-10-4V8z" stroke="currentColor" stroke-width="1.5"/><path d="M4 8l10 4 10-4M14 12v12" stroke="currentColor" stroke-width="1.5"/></svg>',
    tag: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M4 5h12l8 8-10 10-10-10V5z" stroke="currentColor" stroke-width="1.5"/><circle cx="10" cy="10" r="1.5" fill="currentColor"/></svg>',
    file: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M8 3h8l6 6v14a2 2 0 01-2 2H8a2 2 0 01-2-2V5a2 2 0 012-2z" stroke="currentColor" stroke-width="1.5"/><path d="M16 3v6h6" stroke="currentColor" stroke-width="1.5"/></svg>',
    briefcase: '<svg width="28" height="28" viewBox="0 0 28 28" fill="none"><rect x="4" y="8" width="20" height="15" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M10 8V6a2 2 0 012-2h4a2 2 0 012 2v2" stroke="currentColor" stroke-width="1.5"/></svg>',
  };

  try {
    const res = await fetch('/api/products');
    const products = await res.json();
    grid.innerHTML = products.map((p) => `
      <div class="product-card fade-up">
        <div class="product-card-icon">${iconSvgs[p.icon] || iconSvgs.card}</div>
        <h3>${p.name}</h3>
        <p>${p.desc}</p>
      </div>
    `).join('');

    // 重新观察新生成的元素
    document.querySelectorAll('.product-card.fade-up').forEach((el) => observer.observe(el));
  } catch (err) {
    console.error('产品加载失败:', err);
    grid.innerHTML = '<p style="text-align:center;color:var(--color-text-secondary);">产品信息加载中...</p>';
  }
}

// === 咨询表单提交 ===
const contactForm = document.getElementById('contactForm');
const formSuccess = document.getElementById('formSuccess');

if (contactForm) {
  contactForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new FormData(contactForm);
    const data = {
      name: formData.get('name'),
      phone: formData.get('phone'),
      message: formData.get('message'),
    };

    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      const result = await res.json();
      if (result.status === 'ok') {
        contactForm.style.display = 'none';
        formSuccess.style.display = 'block';
      } else {
        alert(result.msg || '提交失败，请重试');
      }
    } catch (err) {
      alert('网络错误，请稍后重试');
    }
  });
}

// === 页面初始化 ===
document.addEventListener('DOMContentLoaded', () => {
  loadProducts();

  // 初始滚动状态检查（页面可能从中间加载）
  if (window.pageYOffset > 10) {
    navbar.style.boxShadow = '0 1px 3px rgba(0,0,0,0.08)';
  }
});
