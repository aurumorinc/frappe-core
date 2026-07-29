from unittest.mock import patch
import frappe
from frappe.tests import IntegrationTestCase
from frappe_core.doc import upsert


class TestDocUpsertIntegrationInternal(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()
		super().tearDown()

	def test_integration_upsert_insert(self):
		unique_desc = "Integration Test Unique ToDo 2026-101"
		filters = [["ToDo", "description", "=", unique_desc]]

		doc = upsert(filters=filters, status="Open", priority="High")

		self.assertTrue(doc.name)
		self.assertEqual(doc.doctype, "ToDo")
		self.assertEqual(doc.description, unique_desc)
		self.assertEqual(doc.status, "Open")
		self.assertEqual(doc.priority, "High")
		self.assertTrue(frappe.db.exists("ToDo", doc.name))

	def test_integration_upsert_update(self):
		unique_desc = "Integration Test Update ToDo 2026-102"
		filters = [["ToDo", "description", "=", unique_desc]]

		doc1 = upsert(filters=filters, status="Open", priority="Medium")
		doc1_name = doc1.name
		self.assertTrue(doc1_name)

		doc2 = upsert(filters=filters, status="Closed", priority="High")

		self.assertEqual(doc2.name, doc1_name)
		self.assertEqual(doc2.status, "Closed")
		self.assertEqual(doc2.priority, "High")

		# Confirm DB state updated
		updated_doc = frappe.get_doc("ToDo", doc1_name)
		self.assertEqual(updated_doc.status, "Closed")

	def test_integration_does_not_exist_fallback(self):
		unique_desc = "Integration Test Fallback ToDo 2026-103"
		filters = [["ToDo", "description", "=", unique_desc]]

		doc1 = upsert(filters=filters, status="Open")
		doc1_name = doc1.name

		original_get_doc = frappe.get_doc

		def mock_get_doc_once(*args, **kwargs):
			if len(args) >= 2 and args[1] == doc1_name:
				raise frappe.DoesNotExistError
			return original_get_doc(*args, **kwargs)

		with patch("frappe.get_doc", side_effect=mock_get_doc_once):
			doc2 = upsert(filters=filters, status="Open")
			self.assertNotEqual(doc2.name, doc1_name)
			self.assertEqual(doc2.description, unique_desc)
