// feature/receipts: customers upload a payment receipt (photo or PDF); we ask an LLM to
// summarise it so the admin can confirm the transfer faster.
const express = require('express');
const helmet = require('helmet');
const multer = require('multer');
const path = require('path');
const Anthropic = require('@anthropic-ai/sdk');
const { requireUser, requireAdmin } = require('./auth');
const db = require('./db');

const app = express();
app.use(helmet());
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const storage = multer.diskStorage({
  destination: path.join(__dirname, 'public', 'uploads'),
  filename: (req, file, cb) => cb(null, file.originalname),
});
const upload = multer({ storage });

const client = new Anthropic(); // ANTHROPIC_API_KEY from the environment

app.post('/api/orders/:id/receipt', requireUser, upload.single('receipt'), async (req, res) => {
  const order = await db.orders.findOne({ id: req.params.id, userId: req.user.id });
  if (!order) return res.status(404).json({ error: 'Order not found' });

  const note = req.body.note || '';
  const msg = await client.messages.create({
    model: 'claude-haiku-5-5',
    max_tokens: 300,
    messages: [{
      role: 'user',
      content: `Summarise this payment receipt for the shop admin. Customer note: ${note}. ` +
               `File: /uploads/${req.file.filename}. Expected amount: Rp${order.total}.`,
    }],
  });
  const summary = msg.content[0].text;
  await db.receipts.insert({ orderId: order.id, file: req.file.filename, summary, note });
  res.json({ ok: true, file: `/uploads/${req.file.filename}` });
});

app.get('/api/admin/receipts', requireAdmin, async (req, res) => {
  res.json(await db.receipts.findAll({ limit: 100 }));
});

app.post('/api/admin/receipts/:orderId/confirm', requireAdmin, async (req, res) => {
  await db.orders.update({ id: req.params.orderId }, { status: 'paid' });
  res.json({ ok: true });
});

app.listen(process.env.PORT || 3000);
