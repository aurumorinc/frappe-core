from unittest.mock import MagicMock, patch
import pymysql
import frappe
from frappe.tests import UnitTestCase
from frappe_core.doc import upsert


class TestDocUpsertUnit(UnitTestCase):
	def test_upsert_validation_failures(self):
		invalid_inputs = [
			None,
			[],
			"[]",
			123,
			{},
		]
		for filters in invalid_inputs:
			with self.subTest(filters=filters):
				with self.assertRaises(frappe.ValidationError):
					upsert(filters=filters)

	def test_upsert_json_string_filters(self):
		json_filters = '[["ToDo", "description", "=", "Unit Test ToDo"]]'
		with patch("frappe.get_list", return_value=[]) as mock_get_list, patch(
			"frappe.new_doc"
		) as mock_new_doc:
			mock_doc = MagicMock()
			mock_new_doc.return_value = mock_doc

			res = upsert(filters=json_filters, description="Unit Test ToDo")

			mock_get_list.assert_called_once_with(
				"ToDo",
				filters=[["ToDo", "description", "=", "Unit Test ToDo"]],
				limit=1,
				pluck="name",
			)
			mock_doc.set.assert_called_once_with("description", "Unit Test ToDo")
			mock_doc.update.assert_called_once_with({"description": "Unit Test ToDo"})
			mock_doc.insert.assert_called_once()
			self.assertEqual(res, mock_doc)

	def test_upsert_request_args_fallback(self):
		json_filters = '[["ToDo", "description", "=", "Fallback Test"]]'
		mock_request = MagicMock()
		mock_request.args.get.side_effect = lambda key: json_filters if key == "filters" else None

		with patch.object(frappe, "request", mock_request), patch(
			"frappe.get_list", return_value=[]
		) as mock_get_list, patch("frappe.new_doc") as mock_new_doc:
			mock_doc = MagicMock()
			mock_new_doc.return_value = mock_doc

			res = upsert(filters=None, status="Open")

			mock_get_list.assert_called_once_with(
				"ToDo",
				filters=[["ToDo", "description", "=", "Fallback Test"]],
				limit=1,
				pluck="name",
			)
			self.assertEqual(res, mock_doc)

	@patch("time.sleep", return_value=None)
	@patch("frappe.db.rollback")
	def test_upsert_deadlock_retry_success(self, mock_rollback, mock_sleep):
		filters = [["ToDo", "description", "=", "Deadlock Test"]]
		with patch("frappe.get_list", return_value=[]), patch("frappe.new_doc") as mock_new_doc:
			mock_doc = MagicMock()
			deadlock_err = pymysql.err.OperationalError(1213, "Deadlock found when trying to get lock")
			mock_doc.insert.side_effect = [deadlock_err, None]
			mock_new_doc.return_value = mock_doc

			res = upsert(filters=filters)

			self.assertEqual(mock_doc.insert.call_count, 2)
			mock_rollback.assert_called_once()
			mock_sleep.assert_called_once()
			self.assertEqual(res, mock_doc)

	@patch("time.sleep", return_value=None)
	@patch("frappe.db.rollback")
	def test_upsert_deadlock_retry_exhausted(self, mock_rollback, mock_sleep):
		filters = [["ToDo", "description", "=", "Exhausted Retry Test"]]
		with patch("frappe.get_list", return_value=[]), patch("frappe.new_doc") as mock_new_doc:
			mock_doc = MagicMock()
			deadlock_err = pymysql.err.OperationalError(1213, "Deadlock found")
			mock_doc.insert.side_effect = deadlock_err
			mock_new_doc.return_value = mock_doc

			with self.assertRaises(pymysql.err.OperationalError) as ctx:
				upsert(filters=filters)

			self.assertEqual(ctx.exception.args[0], 1213)
			self.assertEqual(mock_doc.insert.call_count, 3)
			self.assertEqual(mock_rollback.call_count, 2)
			self.assertEqual(mock_sleep.call_count, 2)

	@patch("time.sleep", return_value=None)
	@patch("frappe.db.rollback")
	def test_upsert_non_retryable_operational_error(self, mock_rollback, mock_sleep):
		filters = [["ToDo", "description", "=", "Non Retryable Error Test"]]
		with patch("frappe.get_list", return_value=[]), patch("frappe.new_doc") as mock_new_doc:
			mock_doc = MagicMock()
			access_err = pymysql.err.OperationalError(1045, "Access denied for user")
			mock_doc.insert.side_effect = access_err
			mock_new_doc.return_value = mock_doc

			with self.assertRaises(pymysql.err.OperationalError) as ctx:
				upsert(filters=filters)

			self.assertEqual(ctx.exception.args[0], 1045)
			self.assertEqual(mock_doc.insert.call_count, 1)
			mock_rollback.assert_not_called()
			mock_sleep.assert_not_called()
