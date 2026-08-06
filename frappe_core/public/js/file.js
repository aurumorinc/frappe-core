frappe.ui.form.on("File", {
	refresh: function (frm) {
		if (!frm.doc.is_private) {
			frm.dashboard.clear_headline();
		}
	},
});
