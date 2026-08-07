import io
import mimetypes
import os
import time
import jwt
from PIL import Image
import frappe
from frappe.core.doctype.file.file import File


def get_file_content(doc) -> bytes | None:
	if hasattr(doc, "content") and doc.content:
		content = doc.content
		if isinstance(content, bytes):
			return content
		if isinstance(content, str):
			return content.encode("utf-8", errors="surrogateescape")

	if hasattr(doc, "_content") and doc._content:
		content = doc._content
		if isinstance(content, bytes):
			return content
		if isinstance(content, str):
			return content.encode("utf-8", errors="surrogateescape")

	try:
		file_path = doc.get_full_path()
		if file_path and os.path.exists(file_path):
			with open(file_path, "rb") as f:
				return f.read()
	except Exception:
		pass

	try:
		content = doc.get_content()
		if isinstance(content, bytes):
			return content
		if isinstance(content, str):
			return content.encode("utf-8", errors="surrogateescape")
	except Exception:
		pass

	return None


def is_image(file_name_or_url: str | None = None, content: bytes | str | None = None) -> bool:
	"""Helper function to validate if a file or content is a raster image eligible for WebP conversion."""
	if file_name_or_url and file_name_or_url.lower().endswith(".webp"):
		return False

	if content:
		if isinstance(content, str):
			content = content.encode("utf-8", errors="surrogateescape")
		try:
			image = Image.open(io.BytesIO(content))
			image.verify()
			return image.format not in ("WEBP", "SVG")
		except Exception:
			return False

	if file_name_or_url:
		mime_type, _ = mimetypes.guess_type(file_name_or_url)
		if mime_type and mime_type.startswith("image/"):
			return mime_type not in ("image/webp", "image/svg+xml")

	return False


class _File(File):
	def after_insert(self):
		super().after_insert()
		self.enqueue_webp_conversion()

	def enqueue_webp_conversion(self):
		if not self.file_name and not self.file_url:
			return

		content = get_file_content(self)

		if is_image(self.file_name or self.file_url, content=content):
			frappe.enqueue(
				"frappe_core.frappe_core.doctype.file.file.convert_image_to_webp",
				file_name=self.name,
				queue="low",
				enqueue_after_commit=True,
			)

	def get_presigned_url(self, expires_in=3600) -> str:
		"""
		Generate a presigned URL for downloading a file securely.
		Defaults to 1 hour expiration.
		"""
		exp = int(time.time()) + expires_in
		payload = {
			"name": self.name,
			"file_name": self.file_name,
			"file_url": self.file_url,
			"exp": exp,
		}

		secret = frappe.conf.get("encryption_key") or frappe.local.site

		token = jwt.encode(payload, secret, algorithm="HS256")

		# Build relative url
		return f"/api/method/frappe_core.file?file_name={self.file_name}&token={token}"

	@property
	def presigned_url(self):
		return self.get_presigned_url()


@frappe.whitelist()
def convert_image_to_webp(file_name: str):
	if not file_name:
		return

	try:
		doc = frappe.get_doc("File", file_name)
	except frappe.DoesNotExistError:
		return

	if doc.file_name and doc.file_name.lower().endswith(".webp"):
		return

	content = get_file_content(doc)

	if not content or not is_image(doc.file_name or doc.file_url, content=content):
		return

	try:
		image = Image.open(io.BytesIO(content))
		image.load()
	except Exception:
		# Not a valid image file, leave unchanged
		return

	if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
		image = image.convert("RGBA")
	else:
		image = image.convert("RGB")

	output = io.BytesIO()
	image.save(output, format="WEBP")
	webp_content = output.getvalue()

	old_full_path = None
	try:
		old_full_path = doc.get_full_path()
	except Exception:
		pass

	new_file_name = doc.file_name
	if new_file_name:
		base_name, ext = os.path.splitext(new_file_name)
		if ext.lower() != ".webp":
			new_file_name = f"{base_name}.webp"

	new_file_url = doc.file_url
	if new_file_url:
		base_url, ext = os.path.splitext(new_file_url)
		if ext.lower() != ".webp":
			new_file_url = f"{base_url}.webp"

	# Write new webp file to disk at new path
	doc.file_name = new_file_name
	doc.file_url = new_file_url
	new_full_path = None
	try:
		new_full_path = doc.get_full_path()
		if new_full_path:
			os.makedirs(os.path.dirname(new_full_path), exist_ok=True)
			with open(new_full_path, "wb") as f:
				f.write(webp_content)
	except Exception:
		pass

	# Update DB values and in-memory cache
	doc.db_set("file_name", new_file_name, update_modified=False)
	doc.db_set("file_url", new_file_url, update_modified=False)
	doc.db_set("file_size", len(webp_content), update_modified=False)
	doc._content = webp_content

	# Clean up old file from disk if path changed and old file exists
	if old_full_path and new_full_path and old_full_path != new_full_path:
		try:
			if os.path.exists(old_full_path):
				os.remove(old_full_path)
		except Exception:
			pass

	frappe.clear_document_cache("File", doc.name)


def has_permission(doc, ptype=None, user=None, debug=False):
	user = user or frappe.session.user

	if user == "Administrator":
		return True

	if not doc.is_private and ptype in ("read", "select"):
		return user != "Guest"

	if user != "Guest" and doc.owner == user:
		return True

	if (
		user != "Guest"
		and ptype in ["read", "write", "share", "submit"]
		and frappe.share.get_shared(
			"File", filters=[["share_name", "=", doc.name]], rights=[ptype], user=user
		)
	):
		return True

	if doc.attached_to_doctype and doc.attached_to_name:
		attached_to_doctype = doc.attached_to_doctype
		attached_to_name = doc.attached_to_name

		try:
			ref_doc = frappe.get_lazy_doc(attached_to_doctype, attached_to_name)
		except (ModuleNotFoundError, ImportError):
			return False
		except frappe.DoesNotExistError:
			frappe.clear_last_message()
			return False

		if ptype in ["write", "create", "delete"]:
			return ref_doc.has_permission("write", debug=debug, user=user)
		else:
			return ref_doc.has_permission("read", debug=debug, user=user)

	return False
