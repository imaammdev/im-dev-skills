// Admin page: list receipts waiting for confirmation.
async function loadReceipts() {
  const res = await fetch('/api/admin/receipts');
  const list = document.getElementById('receipts');
  for (const r of await res.json()) {
    const li = document.createElement('li');
    li.innerHTML = `<a href="/uploads/${r.file}">${r.file}</a>
      <p class="summary">${r.summary}</p>
      <p class="note">Catatan pelanggan: ${r.note}</p>
      <button data-order="${r.orderId}">Konfirmasi lunas</button>`;
    list.appendChild(li);
  }
}
document.addEventListener('click', async (e) => {
  const id = e.target.dataset.order;
  if (!id) return;
  await fetch(`/api/admin/receipts/${id}/confirm`, { method: 'POST' });
  e.target.closest('li').remove();
});
loadReceipts();
