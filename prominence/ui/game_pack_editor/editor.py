from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

_GAME_PACKS_DIR = str(Path("data/game_packs").resolve())


def _parse_value(text: str) -> int | float | str:
    if text.lstrip("-").isdigit():
        return int(text)
    try:
        return float(text)
    except ValueError:
        return text


class GamePackEditor(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("GamePack Editor")
        self.resize(800, 500)

        self._data: dict = {}
        self._path: Path | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # Row 1: file bar
        file_row = QHBoxLayout()
        file_row.addWidget(QLabel("File:"))
        self._file_path_edit = QLineEdit()
        self._file_path_edit.setReadOnly(True)
        file_row.addWidget(self._file_path_edit, stretch=1)
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse)
        file_row.addWidget(browse_btn)
        load_btn = QPushButton("Load")
        load_btn.clicked.connect(self._load)
        file_row.addWidget(load_btn)
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save)
        file_row.addWidget(save_btn)
        root.addLayout(file_row)

        # Row 2: category bar
        cat_row = QHBoxLayout()
        cat_row.addWidget(QLabel("Category:"))
        self._category_combo = QComboBox()
        self._category_combo.currentTextChanged.connect(self._on_category_changed)
        cat_row.addWidget(self._category_combo, stretch=1)
        root.addLayout(cat_row)

        # Row 3: table
        self._table = QTableWidget(0, 2)
        self._table.setHorizontalHeaderLabels(["Entry", "Value"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setColumnWidth(0, 300)
        root.addWidget(self._table, stretch=1)

        # Row 4: action buttons
        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add Row")
        add_btn.clicked.connect(self._add_row)
        btn_row.addWidget(add_btn)
        del_btn = QPushButton("Delete Row")
        del_btn.clicked.connect(self._delete_row)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()
        test_btn = QPushButton("Test Read")
        test_btn.clicked.connect(self._test_read)
        btn_row.addWidget(test_btn)
        root.addLayout(btn_row)

    # ── slots ──────────────────────────────────────────────────────────────

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open GamePack",
            _GAME_PACKS_DIR,
            "JSON files (*.json)",
        )
        if path:
            self._file_path_edit.setText(path)

    def _load(self) -> None:
        path_str = self._file_path_edit.text().strip()
        if not path_str:
            QMessageBox.critical(self, "Load Error", "No file selected.")
            return
        try:
            path = Path(path_str)
            self._data = json.loads(path.read_text(encoding="utf-8"))
            self._path = path
            self._populate_categories()
        except Exception as exc:
            QMessageBox.critical(self, "Load Error", str(exc))

    def _save(self) -> None:
        if self._path is None:
            QMessageBox.critical(self, "Save Error", "No file loaded.")
            return
        self._flush_table_to_data()
        try:
            self._path.write_text(
                json.dumps(self._data, indent=2), encoding="utf-8"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Save Error", str(exc))

    def _on_category_changed(self, category: str) -> None:
        if not category or category not in self._data:
            self._table.setRowCount(0)
            return
        self._populate_table(category)

    def _add_row(self) -> None:
        row = self._table.rowCount()
        self._table.insertRow(row)
        self._table.setItem(row, 0, QTableWidgetItem(""))
        self._table.setItem(row, 1, QTableWidgetItem(""))

    def _delete_row(self) -> None:
        row = self._table.currentRow()
        if row >= 0:
            self._table.removeRow(row)

    def _test_read(self) -> None:
        QMessageBox.information(
            self, "Test Read", "Not implemented (no live session)."
        )

    # ── helpers ────────────────────────────────────────────────────────────

    def _populate_categories(self) -> None:
        self._category_combo.blockSignals(True)
        self._category_combo.clear()
        for key in self._data:
            self._category_combo.addItem(key)
        self._category_combo.blockSignals(False)
        if self._category_combo.count():
            first = self._category_combo.itemText(0)
            self._category_combo.setCurrentIndex(0)
            self._populate_table(first)

    def _populate_table(self, category: str) -> None:
        self._table.setRowCount(0)
        section = self._data.get(category, {})
        if not isinstance(section, dict):
            return
        for key, val in section.items():
            row = self._table.rowCount()
            self._table.insertRow(row)
            key_item = QTableWidgetItem(str(key))
            key_item.setFlags(key_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self._table.setItem(row, 0, key_item)
            self._table.setItem(row, 1, QTableWidgetItem(str(val)))

    def _flush_table_to_data(self) -> None:
        category = self._category_combo.currentText()
        if not category:
            return
        section: dict = {}
        for row in range(self._table.rowCount()):
            key_item = self._table.item(row, 0)
            val_item = self._table.item(row, 1)
            if key_item is None:
                continue
            key = key_item.text()
            raw = val_item.text() if val_item else ""
            section[key] = _parse_value(raw)
        self._data[category] = section
