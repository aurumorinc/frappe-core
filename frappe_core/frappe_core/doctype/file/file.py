import time
import jwt
import frappe
from frappe.core.doctype.file.file import File


class _File(File):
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

