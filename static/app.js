// 表をスマホで縦並びにするとき、各セルに見出しを付ける
document.querySelectorAll('.stack').forEach(t => {
  const heads = [...t.rows[0].cells].map(c => c.textContent);
  [...t.querySelectorAll('tbody tr')].forEach(r => [...r.cells].forEach((c, i) => c.dataset.l = heads[i] || ''));
});
