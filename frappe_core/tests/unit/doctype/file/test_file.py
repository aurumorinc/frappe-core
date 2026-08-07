import io
from PIL import Image
import frappe
from frappe.tests import IntegrationTestCase

class TestFile(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        self.test_files = []
        
        self.test_file_name = "_test_presigned.txt"
        if frappe.db.exists("File", {"file_name": self.test_file_name}):
            frappe.delete_doc("File", frappe.db.get_value("File", {"file_name": self.test_file_name}, "name"), force=1)
            
        self.test_file = frappe.get_doc({
            "doctype": "File",
            "file_name": self.test_file_name,
            "content": b"test content",
            "is_private": 1
        }).insert()
        
        self.test_files.append(self.test_file.name)
        
    def tearDown(self):
        # Delete physical files explicitly to prevent orphan files after rollback
        for file_name in self.test_files:
            if frappe.db.exists("File", file_name):
                frappe.delete_doc("File", file_name, force=1)
                
        frappe.db.rollback()
        super().tearDown()

    def test_generate_presigned_url(self):
        url = self.test_file.presigned_url
        self.assertTrue(url.startswith("/api/method/frappe_core.file"))
        self.assertFalse(url.startswith("http://"))
        self.assertFalse(url.startswith("https://"))
        self.assertNotIn(".download", url)
        self.assertIn(f"file_name={self.test_file.file_name}", url)
        self.assertIn("token=", url)
        
    def test_public_file_presigned_url(self):
        public_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_public_presigned.txt",
            "content": b"public content",
            "is_private": 0
        }).insert()
        
        self.test_files.append(public_file.name)
        
        url = public_file.presigned_url
        self.assertTrue(url.startswith("/api/method/frappe_core.file"))
        self.assertFalse(url.startswith("http://"))
        self.assertFalse(url.startswith("https://"))
        self.assertIn(f"file_name={public_file.file_name}", url)
        self.assertIn("token=", url)

    def test_public_file_permission_logged_in_user(self):
        public_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_public_perm_user.txt",
            "content": b"public content",
            "is_private": 0
        }).insert()
        self.test_files.append(public_file.name)

        self.assertTrue(public_file.has_permission("read", user="Administrator"))

    def test_public_file_permission_guest_user(self):
        public_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_public_perm_guest.txt",
            "content": b"public content",
            "is_private": 0
        }).insert()
        self.test_files.append(public_file.name)

        self.assertFalse(public_file.has_permission("read", user="Guest"))

    def test_convert_image_to_webp(self):
        # Generate synthetic JPEG image in memory
        img_buf = io.BytesIO()
        img = Image.new("RGB", (50, 50), color="red")
        img.save(img_buf, format="JPEG")
        jpeg_content = img_buf.getvalue()

        image_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_image_sample.jpg",
            "content": jpeg_content,
            "is_private": 1
        }).insert()
        self.test_files.append(image_file.name)

        self.assertTrue(image_file.file_name.endswith(".webp"))
        
        output_img = Image.open(io.BytesIO(image_file.get_content()))
        self.assertEqual(output_img.format, "WEBP")

    def test_non_image_file_remains_unchanged(self):
        text_content = b"Hello, this is non-image content."
        text_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_document.txt",
            "content": text_content,
            "is_private": 1
        }).insert()
        self.test_files.append(text_file.name)

        self.assertEqual(text_file.file_name, "_test_document.txt")
        self.assertEqual(text_file.get_content(), text_content)

    def test_patch_convert_existing_images(self):
        import os
        from frappe_core.patches.convert_existing_images_to_webp import execute as run_patch

        img_buf = io.BytesIO()
        img = Image.new("RGB", (30, 30), color="green")
        img.save(img_buf, format="JPEG")
        jpeg_content = img_buf.getvalue()

        legacy_file = frappe.get_doc({
            "doctype": "File",
            "file_name": "_test_patch_image.jpg",
            "content": jpeg_content,
            "is_private": 1
        }).insert()
        self.test_files.append(legacy_file.name)

        # Write original JPEG bytes to a .jpg path on disk and update DB to simulate a legacy record
        webp_path = legacy_file.get_full_path()
        jpg_path = webp_path.rsplit(".", 1)[0] + ".jpg"

        with open(jpg_path, "wb") as f:
            f.write(jpeg_content)

        if os.path.exists(webp_path):
            os.remove(webp_path)

        frappe.db.set_value("File", legacy_file.name, "file_name", "_test_patch_image.jpg")
        frappe.db.set_value("File", legacy_file.name, "file_url", f"/private/files/{os.path.basename(jpg_path)}")

        # Run patch
        run_patch()

        updated_doc = frappe.get_doc("File", legacy_file.name)
        self.assertTrue(updated_doc.file_name.endswith(".webp"))
        output_img = Image.open(io.BytesIO(updated_doc.get_content()))
        self.assertEqual(output_img.format, "WEBP")



