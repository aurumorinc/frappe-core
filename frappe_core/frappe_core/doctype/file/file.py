import io
import os
import time
import jwt
from PIL import Image
import frappe
from frappe.core.doctype.file.file import File


class _File(File):
	def before_insert(self):
		self.convert_image_to_webp()
		super().before_insert()

	def validate(self):
		self.convert_image_to_webp()
		super().validate()

	def convert_image_to_webp(self):
		content = None
		if hasattr(self, "content") and self.content:
			content = self.content if isinstance(self.content, bytes) else self.content.encode("utf-8")
		elif self.file_url:
			try:
				content = self.get_content()
			except Exception:
				content = None

		if not content:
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

		if self.file_name:
			base_name, ext = os.path.splitext(self.file_name)
			if ext.lower() != ".webp":
				self.file_name = f"{base_name}.webp"

		if self.file_url:
			base_url, ext = os.path.splitext(self.file_url)
			if ext.lower() != ".webp":
				self.file_url = f"{base_url}.webp"

		self.content = webp_content
		self._content = webp_content
		self.file_size = len(webp_content)

		try:
			full_path = self.get_full_path()
			if full_path and not os.path.exists(full_path):
				os.makedirs(os.path.dirname(full_path), exist_ok=True)
				with open(full_path, "wb") as f:
					f.write(webp_content)
		except Exception:
			pass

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

