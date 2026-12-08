// Session auth (express-session, cookie: httpOnly, secure, sameSite 'lax'), set up in index.js.
function requireUser(req, res, next) {
  if (!req.session || !req.session.userId) return res.status(401).json({ error: 'Login required' });
  req.user = { id: req.session.userId, role: req.session.role };
  next();
}
function requireAdmin(req, res, next) {
  requireUser(req, res, () => (req.user.role === 'admin' ? next() : res.status(403).json({ error: 'Admins only' })));
}
module.exports = { requireUser, requireAdmin };
