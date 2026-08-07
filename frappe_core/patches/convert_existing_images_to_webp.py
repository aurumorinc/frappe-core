import io
import os
from PIL import Image
import frappe


def execute():
	files = frappe.get_all("File", fields=["name", "file_name", "file_url", "is_private"])
	for f in files:
		file_name = f.get("file_name") or ""
		file_url = f.get("file_url") or ""

		if file_name.lower().endswith(".webp") or file_url.lower().endswith(".webp"):
			continue

		try:
			doc = frappe.get_doc("File", f["name"])
		except Exception:
			continue

		try:
			content = doc.get_content()
		except Exception:
			content = None

		if not content:
			continue

		try:
			image = Image.open(
				io.BytesIO(content if isinstance(content, bytes) else content.encode("utf-8"))
			)
			image.load()
		except Exception:
			# Not a valid image file, skip
			continue

		old_file_path = None
		try:
			old_file_path = doc.get_full_path()
		except Exception:
			old_file_path = None

		doc.content = content
		doc._content = content
		doc.flags.ignore_file_validate = True

		# doc.save() triggers _File.validate() -> convert_image_to_webp()
		doc.save(ignore_permissions=True)

		# Clean up old file on disk if it existed at old path and differs from new path
		try:
			new_file_path = doc.get_full_path()
			if old_file_path and os.path.exists(old_file_path) and old_file_path != new_file_path:
				os.remove(old_file_path)
		except Exception:
			pass
