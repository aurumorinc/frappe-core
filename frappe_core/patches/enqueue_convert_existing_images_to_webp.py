import frappe


def execute():
	files = frappe.get_all("File", fields=["name", "file_name", "file_url"])
	for f in files:
		file_name = f.get("file_name") or ""
		file_url = f.get("file_url") or ""

		if file_name.lower().endswith(".webp") or file_url.lower().endswith(".webp"):
			continue

		try:
			frappe.enqueue(
				"frappe_core.frappe_core.doctype.file.file.convert_image_to_webp",
				file_name=f["name"],
				queue="low",
			)
		except Exception:
			continue
