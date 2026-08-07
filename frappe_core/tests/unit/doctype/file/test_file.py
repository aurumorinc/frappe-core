import io
from unittest.mock import patch
from PIL import Image
import frappe
from frappe.tests import IntegrationTestCase
from frappe_core.frappe_core.doctype.file.file import convert_image_to_webp, is_image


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

    def test_is_image_helper(self):
        img_buf = io.BytesIO()
        img = Image.new("RGB", (20, 20), color="red")
        img.save(img_buf, format="JPEG")
        jpeg_bytes = img_buf.getvalue()

        png_buf = io.BytesIO()
        png_img = Image.new("RGBA", (20, 20), color="blue")
        png_img.save(png_buf, format="PNG")
        png_bytes = png_buf.getvalue()

        self.assertTrue(is_image("photo.jpg", content=jpeg_bytes))
        self.assertTrue(is_image("image.png", content=png_bytes))
        self.assertTrue(is_image("photo.jpeg"))
        self.assertFalse(is_image("photo.webp"))
        self.assertFalse(is_image("vector.svg"))
        self.assertFalse(is_image("doc.txt", content=b"hello world"))

    def test_enqueue_convert_image_to_webp_on_insert(self):
        img_buf = io.BytesIO()
        img = Image.new("RGB", (30, 30), color="blue")
        img.save(img_buf, format="JPEG")
        jpeg_content = img_buf.getvalue()

        with patch("frappe.enqueue") as mock_enqueue:
            image_file = frappe.get_doc({
                "doctype": "File",
                "file_name": "_test_enqueue_sample.jpg",
                "content": jpeg_content,
                "is_private": 1
            }).insert()
            self.test_files.append(image_file.name)

            mock_enqueue.assert_called_once_with(
                "frappe_core.frappe_core.doctype.file.file.convert_image_to_webp",
                file_name=image_file.name,
                queue="low",
                enqueue_after_commit=True,
            )

    def test_convert_image_to_webp(self):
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

        convert_image_to_webp(image_file.name)

        updated_doc = frappe.get_doc("File", image_file.name)
        self.assertTrue(updated_doc.file_name.endswith(".webp"))

        output_img = Image.open(io.BytesIO(updated_doc.get_content()))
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
        from frappe_core.patches.enqueue_convert_existing_images_to_webp import execute as run_patch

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

        with patch("frappe.enqueue") as mock_enqueue:
            run_patch()
            mock_enqueue.assert_any_call(
                "frappe_core.frappe_core.doctype.file.file.convert_image_to_webp",
                file_name=legacy_file.name,
                queue="low",
            )
