# keygen_gui.py - basic gui for user key handling and crypto demo

import sys, os, zipfile, requests
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QLabel, QTextEdit, QMessageBox, QFileDialog
)
from cryptography_commands import (
    generate_rsa_keypair, private_key_to_pem, public_key_to_pem,
    sign_and_encrypt_pubkey, aes_decrypt, verify_image_signature
)

class KeyGenApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RSA Keypair Generator (Student Version)")
        self.resize(700, 750)
        self.layout = QVBoxLayout(self)
        self.setLayout(self.layout)

        # main ui buttons
        self.gen_btn = QPushButton("Generate RSA Keypair")
        self.gen_btn.clicked.connect(self.generate_keys)
        self.layout.addWidget(self.gen_btn)

        # for private key
        self.priv_label = QLabel("Private Key (PEM):")
        self.priv_box = QTextEdit()
        self.priv_box.setReadOnly(True)
        self.priv_label.hide()
        self.priv_box.hide()

        # for public key
        self.pub_label = QLabel("Public Key (PEM):")
        self.pub_box = QTextEdit()
        self.pub_box.setReadOnly(True)
        self.pub_label.hide()
        self.pub_box.hide()

        self.save_alert = QLabel(
            "<span style='color:red; font-weight:bold;'>save these keys somewhere you won't lose them!!</span>"
        )
        self.save_alert.hide()
        self.next_btn = QPushButton("Next")
        self.next_btn.clicked.connect(self.go_to_sign_stage)
        self.next_btn.hide()

        self.sign_btn = QPushButton("Sign and Encrypt Public Key")
        self.sign_btn.clicked.connect(self.sign_and_encrypt_pubkey_gui)
        self.sign_btn.hide()

        self.send_btn = QPushButton("Send .bin to Website")
        self.send_btn.clicked.connect(self.send_to_website)
        self.send_btn.hide()

        self.upload_zip_btn = QPushButton("Upload ZIP from Website")
        self.upload_zip_btn.clicked.connect(self.select_zip_file)
        self.layout.addWidget(self.upload_zip_btn)

        self.zip_file_label = QLabel("")
        self.layout.addWidget(self.zip_file_label)

        self.verify_btn = QPushButton("Verify Signature")
        self.verify_btn.clicked.connect(self.verify_signature)
        self.verify_btn.hide()
        self.layout.addWidget(self.verify_btn)

        self.decrypt_btn = QPushButton("Decrypt and Extract")
        self.decrypt_btn.clicked.connect(self.decrypt_zip_file)
        self.decrypt_btn.hide()
        self.layout.addWidget(self.decrypt_btn)

        self.selected_zip_path = None
        self.last_jpeg_path = None
        self.last_sig_path = None
        self.status_label = QLabel("")
        self.layout.addWidget(self.status_label)
        self.final_heading = QLabel("")
        self.layout.addWidget(self.final_heading)
        self.final_heading.hide()

        
        self.layout.addWidget(self.priv_label)
        self.layout.addWidget(self.priv_box)
        self.layout.addWidget(self.pub_label)
        self.layout.addWidget(self.pub_box)
        self.layout.addWidget(self.save_alert)
        self.layout.addWidget(self.next_btn)
        self.layout.addWidget(self.sign_btn)
        self.layout.addWidget(self.send_btn)

        
        self.user_private_key = None
        self.user_public_key = None

        # these are for the demo, normally you would load from a config file or env
        self.demo_system_private_key, self.demo_system_public_key = generate_rsa_keypair()
        self.demo_aes_key = b'0123456789abcdef0123456789abcdef'  # literally just a hardcoded aes key

        self.signature_verified = False

    def generate_keys(self):
        priv, pub = generate_rsa_keypair()
        self.user_private_key = priv
        self.user_public_key = pub
        priv_pem = private_key_to_pem(priv)
        pub_pem = public_key_to_pem(pub)

        if not hasattr(self, 'keys_shown') or not self.keys_shown:
            self.layout.addWidget(self.priv_label)
            self.layout.addWidget(self.priv_box)
            self.layout.addWidget(self.pub_label)
            self.layout.addWidget(self.pub_box)
            self.layout.addWidget(self.save_alert)
            self.layout.addWidget(self.next_btn)
            self.keys_shown = True

        self.priv_box.setText(priv_pem)
        self.pub_box.setText(pub_pem)
        self.priv_label.show()
        self.priv_box.show()
        self.pub_label.show()
        self.pub_box.show()
        self.save_alert.show()
        self.next_btn.show()
        self.status_label.setText("RSA keypair done.")
        self.sign_btn.hide()
        self.send_btn.hide()

    def go_to_sign_stage(self):
        self.priv_label.hide()
        self.priv_box.hide()
        self.pub_label.hide()
        self.pub_box.hide()
        self.save_alert.hide()
        self.next_btn.hide()
        self.gen_btn.hide()
        if not hasattr(self, 'sign_btn_added') or not self.sign_btn_added:
            self.layout.addWidget(self.sign_btn)
            self.sign_btn_added = True
        self.sign_btn.show()
        self.status_label.setText("ready to sign & encrypt your public key.")

    def sign_and_encrypt_pubkey_gui(self):
        self.sign_btn.hide()
        if not self.user_public_key:
            QMessageBox.warning(self, "No key", "pls generate your keys first")
            return
        sys_priv = self.demo_system_private_key
        sys_pub = self.demo_system_public_key
        aes_key = self.demo_aes_key
        sign_and_encrypt_pubkey(self.user_public_key, sys_priv, sys_pub, aes_key)
        self.status_label.setText("signed/encrypted user pubkey. check ./dump/signed_encrypted_user_pubkey.bin")
        if not hasattr(self, 'send_btn_added') or not self.send_btn_added:
            self.layout.addWidget(self.send_btn)
            self.send_btn_added = True
        self.send_btn.show()

    def send_to_website(self):
        file_path = './dump/signed_encrypted_user_pubkey.bin'
        if not os.path.exists(file_path):
            QMessageBox.warning(self, "missing .bin", "nothing to send, run sign/encrypt first")
            return
        self.send_btn.hide()
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                url = "http://localhost:8000/api/upload-userkey/"
                r = requests.post(url, files=files)
                try:
                    resp_json = r.json()
                except Exception:
                    resp_json = {}
                if r.status_code == 200:
                    msg = resp_json.get('message', 'Success')
                    self.status_label.setText(f"sent! server says: {msg}")
                    pub_pem = self.pub_box.toPlainText().strip()
                    self.final_heading.setText(
                        f"<h2>Registered:</h2><pre style='font-size:11px'>{pub_pem}</pre><p>Ready for use.</p>"
                    )
                    self.final_heading.show()
                elif r.status_code == 400 and (
                    ('already registered' in r.text.lower()) or
                    ('already exists' in r.text.lower())
                ):
                    self.status_label.setText("key already registered.")
                    QMessageBox.warning(self, "Duplicate", "This public key already exists. Make a new one.")
                elif 'error' in resp_json:
                    self.status_label.setText(f"error: {resp_json['error']}")
                    QMessageBox.warning(self, "Error", resp_json['error'])
                else:
                    self.status_label.setText(f"fail. status: {r.status_code}, resp: {r.text}")
                    QMessageBox.warning(self, "Error", f"fail.\nStatus: {r.status_code}\nResp: {r.text}")
        except Exception as e:
            self.status_label.setText(f"err sending: {e}")
            QMessageBox.critical(self, "Exception", f"error:\n{e}")

    def select_zip_file(self):
        file_dialog = QFileDialog(self)
        file_dialog.setNameFilter("ZIP Files (*.zip)")
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        if file_dialog.exec():
            zip_paths = file_dialog.selectedFiles()
            if zip_paths:
                self.selected_zip_path = zip_paths[0]
                self.zip_file_label.setText(f"Selected ZIP: <b>{os.path.basename(self.selected_zip_path)}</b>")
                self.verify_btn.show()
                self.decrypt_btn.hide()
                self.signature_verified = False
                self.last_jpeg_path = None
                self.last_sig_path = None
            else:
                self.zip_file_label.setText("No ZIP selected.")
                self.verify_btn.hide()
                self.decrypt_btn.hide()
                self.signature_verified = False
                self.last_jpeg_path = None
                self.last_sig_path = None

    def verify_signature(self):
        if not self.selected_zip_path or not os.path.isfile(self.selected_zip_path):
            QMessageBox.warning(self, "No file", "pick a ZIP file first")
            return
        try:
            with zipfile.ZipFile(self.selected_zip_path, 'r') as zip_ref:
                zip_contents = zip_ref.namelist()
                if "encrypted_image.jpg.aes" not in zip_contents or "encrypted_signature.sig.aes" not in zip_contents:
                    QMessageBox.critical(self, "ZIP Error", "ZIP is missing stuff")
                    self.decrypt_btn.hide()
                    return
                encrypted_jpeg = zip_ref.read("encrypted_image.jpg.aes")
                encrypted_sig = zip_ref.read("encrypted_signature.sig.aes")
        except Exception as e:
            QMessageBox.critical(self, "ZIP Error", f"Failed to read ZIP: {e}")
            self.decrypt_btn.hide()
            return

        try:
            aes_key = self.demo_aes_key
            decrypted_jpeg = aes_decrypt(encrypted_jpeg, aes_key)
            decrypted_sig = aes_decrypt(encrypted_sig, aes_key)
        except Exception as e:
            QMessageBox.critical(self, "AES Error", f"fail: {e}")
            self.decrypt_btn.hide()
            return

        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_jpg:
            temp_jpg.write(decrypted_jpeg)
            jpeg_temp_path = temp_jpg.name
        with tempfile.NamedTemporaryFile(delete=False, suffix=".sig") as temp_sig:
            temp_sig.write(decrypted_sig)
            sig_temp_path = temp_sig.name

        pubkey_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "website_public.pem")
        if not os.path.exists(pubkey_path):
            QMessageBox.critical(self, "No Key", f"website_public.pem not found here:\n{pubkey_path}")
            self.decrypt_btn.hide()
            return

        valid, details = verify_image_signature(jpeg_temp_path, sig_temp_path, pubkey_path)

        try:
            os.remove(jpeg_temp_path)
            os.remove(sig_temp_path)
        except Exception:
            pass

        if valid:
            QMessageBox.information(self, "Sig OK", details)
            self.signature_verified = True
            self.decrypt_btn.show()
        else:
            QMessageBox.critical(self, "Sig BAD", details)
            self.signature_verified = False
            self.decrypt_btn.hide()

    def decrypt_zip_file(self):
        if not self.signature_verified:
            QMessageBox.warning(self, "Not Verified", "do signature check first!")
            return
        if not self.selected_zip_path or not os.path.isfile(self.selected_zip_path):
            QMessageBox.warning(self, "No file", "select a ZIP file first.")
            return
        try:
            with zipfile.ZipFile(self.selected_zip_path, 'r') as zip_ref:
                zip_contents = zip_ref.namelist()
                if "encrypted_image.jpg.aes" not in zip_contents or "encrypted_signature.sig.aes" not in zip_contents:
                    QMessageBox.critical(self, "ZIP Error", "ZIP is missing stuff")
                    return
                encrypted_jpeg = zip_ref.read("encrypted_image.jpg.aes")
                encrypted_sig = zip_ref.read("encrypted_signature.sig.aes")
        except Exception as e:
            QMessageBox.critical(self, "ZIP Error", f"Failed to read ZIP: {e}")
            return
        try:
            aes_key = self.demo_aes_key
            decrypted_jpeg = aes_decrypt(encrypted_jpeg, aes_key)
            decrypted_sig = aes_decrypt(encrypted_sig, aes_key)
        except Exception as e:
            QMessageBox.critical(self, "AES Error", f"fail: {e}")
            return
        try:
            jpeg_save_path, _ = QFileDialog.getSaveFileName(
                self, "Save JPEG", "decrypted_image.jpg", "JPEG Files (*.jpg *.jpeg);;All Files (*)"
            )
            if jpeg_save_path:
                with open(jpeg_save_path, 'wb') as f:
                    f.write(decrypted_jpeg)
            else:
                QMessageBox.information(self, "Cancelled", "Saving JPEG cancelled.")
                return

            sig_save_path, _ = QFileDialog.getSaveFileName(
                self, "Save Signature", "decrypted_signature.sig", "Signature Files (*.sig);;All Files (*)"
            )
            if sig_save_path:
                with open(sig_save_path, 'wb') as f:
                    f.write(decrypted_sig)
            else:
                QMessageBox.information(self, "Cancelled", "Saving sig cancelled.")
                return

            self.last_jpeg_path = jpeg_save_path
            self.last_sig_path = sig_save_path

            QMessageBox.information(
                self, "Success!",
                f"Files saved:\n\nImage: {jpeg_save_path}\nSignature: {sig_save_path}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = KeyGenApp()
    w.show()
    sys.exit(app.exec())
