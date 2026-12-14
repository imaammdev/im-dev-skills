import unittest

import forms


class LabelsTest(unittest.TestCase):
    def test_signup_labels(self):
        self.assertEqual(forms.labels("/signup"), ["Nama lengkap", "Email", "Kata sandi"])

    def test_login_labels(self):
        self.assertEqual(forms.labels("/login"), ["Email", "Kata sandi"])

    def test_each_label_names_its_field(self):
        html = forms.render("/checkout")
        self.assertIn('<label for="f-phone">Nomor WhatsApp</label>', html)
        self.assertIn('<input id="f-phone" name="phone" type="tel" required>', html)


class SubmitTest(unittest.TestCase):
    def test_missing_field_is_reported_by_its_label(self):
        html = forms.submit("/login", {"email": "sari@example.com"})
        self.assertIn("Kata sandi wajib diisi", html)

    def test_complete_form_shows_the_done_message(self):
        html = forms.submit("/orders/track", {"order_id": "TS-1042"})
        self.assertEqual(html, "<h1>Pesanan sedang dikirim</h1>")


if __name__ == "__main__":
    unittest.main()
