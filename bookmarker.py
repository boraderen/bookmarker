#!/usr/bin/env python3
import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QAction, QFileDialog, QLabel, QTreeWidget, QTreeWidgetItem,
                            QSplitter, QInputDialog, QMenu, QMessageBox)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QColor, QKeySequence
from PyQt5.QtCore import Qt, QSize, pyqtSignal
import fitz  # PyMuPDF

class PDFViewer(QWidget):
    """Widget for displaying PDF pages"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc = None
        self.current_page = 0
        self.total_pages = 0
        self.zoom_factor = 1.2
        self.pixmap = None
        self.fit_to_width = True  # Default to fit to width
        
        self.setFocusPolicy(Qt.StrongFocus)
        
        self.layout = QVBoxLayout(self)
        
        # Page counter label
        self.page_counter = QLabel("0/0")
        self.page_counter.setAlignment(Qt.AlignRight)
        self.layout.addWidget(self.page_counter)
        
        # PDF display area
        self.pdf_label = QLabel()
        self.pdf_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.pdf_label)
        
        self.setLayout(self.layout)
        
    def load_document(self, file_path):
        """Load a PDF document"""
        try:
            # Close any previously opened document first
            if self.doc:
                self.doc.close()
                
            # Try to open with more robust error handling
            try:
                self.doc = fitz.open(file_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to open PDF: {str(e)}")
                return False
                
            if not self.doc:
                QMessageBox.critical(self, "Error", "Failed to open PDF: Unknown error")
                return False
                
            self.total_pages = len(self.doc)
            if self.total_pages == 0:
                QMessageBox.warning(self, "Warning", "PDF has no pages")
                return False
                
            self.current_page = 0
            self.update_page_counter()
            self.render_current_page()
            return True
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open PDF: {str(e)}")
            return False
    
    def update_page_counter(self):
        """Update the page counter display"""
        if self.doc:
            self.page_counter.setText(f"{self.current_page + 1}/{self.total_pages}")
        else:
            self.page_counter.setText("0/0")
    
    def render_current_page(self):
        """Render the current page of the PDF"""
        if not self.doc:
            return
        
        try:
            page = self.doc.load_page(self.current_page)
            
            # Calculate zoom factor based on widget size if fit to width is enabled
            if self.fit_to_width:
                # Get available width (accounting for some padding)
                available_width = self.width() - 20
                # Get page width
                page_width = page.rect.width
                # Calculate zoom factor to fit width
                self.zoom_factor = available_width / page_width
            
            mat = fitz.Matrix(self.zoom_factor, self.zoom_factor)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            
            # Convert pixmap to QImage
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
            
            # Convert QImage to QPixmap and display it
            self.pixmap = QPixmap.fromImage(img)
            self.pdf_label.setPixmap(self.pixmap)
            self.update_page_counter()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to render page: {str(e)}")
    
    def resizeEvent(self, event):
        """Handle resize events"""
        # No longer trigger render_current_page on resize to prevent automatic rescaling
        super().resizeEvent(event)
    
    def toggle_fit_mode(self):
        """Toggle between fit to width and custom zoom"""
        self.fit_to_width = not self.fit_to_width
        self.render_current_page()
    
    def zoom_in(self):
        """Zoom in the PDF"""
        if self.fit_to_width:
            self.fit_to_width = False
        self.zoom_factor *= 1.2
        self.render_current_page()
    
    def zoom_out(self):
        """Zoom out the PDF"""
        if self.fit_to_width:
            self.fit_to_width = False
        self.zoom_factor /= 1.2
        self.render_current_page()
    
    def next_page(self):
        """Go to the next page"""
        if self.doc and self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.render_current_page()
            return True
        return False
    
    def prev_page(self):
        """Go to the previous page"""
        if self.doc and self.current_page > 0:
            self.current_page -= 1
            self.render_current_page()
            return True
        return False
    
    def go_to_page(self, page_num):
        """Go to a specific page"""
        if self.doc and 0 <= page_num < self.total_pages:
            self.current_page = page_num
            self.render_current_page()
            return True
        return False
    
    def keyPressEvent(self, event):
        """Handle key press events"""
        if event.key() == Qt.Key_Left:
            self.prev_page()
        elif event.key() == Qt.Key_Right:
            self.next_page()
        elif event.key() == Qt.Key_Plus or event.key() == Qt.Key_Equal:
            self.zoom_in()
        elif event.key() == Qt.Key_Minus:
            self.zoom_out()
        elif event.key() == Qt.Key_F:
            self.toggle_fit_mode()
        else:
            # Pass other key events to parent
            super().keyPressEvent(event)
    
    def contextMenuEvent(self, event):
        """Show context menu on right-click"""
        if not self.doc:
            return
            
        menu = QMenu(self)
        add_outline_action = menu.addAction("Add Outline")
        menu.addSeparator()
        
        # Add zoom controls
        zoom_in_action = menu.addAction("Zoom In")
        zoom_out_action = menu.addAction("Zoom Out")
        fit_width_action = menu.addAction("Fit to Width")
        fit_width_action.setCheckable(True)
        fit_width_action.setChecked(self.fit_to_width)
        
        action = menu.exec_(self.mapToGlobal(event.pos()))
        
        if action == add_outline_action:
            title, ok = QInputDialog.getText(self, "Add Outline", "Outline Title:")
            if ok and title:
                self.parent().parent().add_outline(title, self.current_page)
        elif action == zoom_in_action:
            self.zoom_in()
        elif action == zoom_out_action:
            self.zoom_out()
        elif action == fit_width_action:
            self.toggle_fit_mode()


class OutlineTreeWidget(QTreeWidget):
    """Widget for displaying and managing PDF outlines"""
    outline_selected = pyqtSignal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabel("Outlines")
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        self.itemDoubleClicked.connect(self.edit_outline)
        self.itemClicked.connect(self.on_item_clicked)
        self.setExpandsOnDoubleClick(False)
        
        # Set focus policy to handle keyboard navigation
        self.setFocusPolicy(Qt.StrongFocus)
    
    def get_main_window(self):
        """Get the main PDFBookmarker window instance"""
        parent = self.parent()
        while parent and not isinstance(parent, PDFBookmarker):
            parent = parent.parent()
        return parent if isinstance(parent, PDFBookmarker) else None
    
    def on_item_clicked(self, item, column):
        """Handle outline item click"""
        page_num = item.data(0, Qt.UserRole)
        if page_num is not None:
            self.outline_selected.emit(page_num)
    
    def on_item_changed(self, item, column):
        """Handle item text changes after editing"""
        # This is kept for compatibility but should not be called anymore
        # since we're using dialog-based editing
        pass
    
    def keyPressEvent(self, event):
        """Handle key press events"""
        # Remove in-place editing handling
        if event.key() == Qt.Key_Backspace:
            self.delete_selected_outline()
        elif event.key() == Qt.Key_Up:
            # Move selection up
            current = self.currentItem()
            if current:
                try:
                    index = self.indexOfTopLevelItem(current)
                    if index > 0 and not current.parent():
                        # Select previous top-level item
                        self.setCurrentItem(self.topLevelItem(index - 1))
                        self.on_item_clicked(self.currentItem(), 0)
                    elif current.parent():
                        # Handle child items
                        parent = current.parent()
                        index = parent.indexOfChild(current)
                        if index > 0:
                            # Select previous sibling
                            self.setCurrentItem(parent.child(index - 1))
                        else:
                            # Select parent
                            self.setCurrentItem(parent)
                        self.on_item_clicked(self.currentItem(), 0)
                    else:
                        super().keyPressEvent(event)
                except Exception:
                    super().keyPressEvent(event)
            else:
                super().keyPressEvent(event)
        elif event.key() == Qt.Key_Down:
            # Move selection down
            current = self.currentItem()
            if current:
                try:
                    if current.childCount() > 0 and current.isExpanded():
                        # Select first child if expanded
                        self.setCurrentItem(current.child(0))
                        self.on_item_clicked(self.currentItem(), 0)
                    elif not current.parent():
                        # Handle top-level items
                        index = self.indexOfTopLevelItem(current)
                        if index < self.topLevelItemCount() - 1:
                            # Select next top-level item
                            self.setCurrentItem(self.topLevelItem(index + 1))
                            self.on_item_clicked(self.currentItem(), 0)
                        else:
                            super().keyPressEvent(event)
                    else:
                        # Handle child items
                        parent = current.parent()
                        index = parent.indexOfChild(current)
                        if index < parent.childCount() - 1:
                            # Select next sibling
                            self.setCurrentItem(parent.child(index + 1))
                            self.on_item_clicked(self.currentItem(), 0)
                        elif parent.parent():
                            # Try to move to parent's next sibling
                            grandparent = parent.parent()
                            parent_index = grandparent.indexOfChild(parent)
                            if parent_index < grandparent.childCount() - 1:
                                self.setCurrentItem(grandparent.child(parent_index + 1))
                                self.on_item_clicked(self.currentItem(), 0)
                        else:
                            # Try to move to next top-level item
                            parent_index = self.indexOfTopLevelItem(parent)
                            if parent_index < self.topLevelItemCount() - 1:
                                self.setCurrentItem(self.topLevelItem(parent_index + 1))
                                self.on_item_clicked(self.currentItem(), 0)
                except Exception:
                    super().keyPressEvent(event)
            else:
                super().keyPressEvent(event)
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # Edit the current item on Enter/Return
            current = self.currentItem()
            if current:
                self.edit_outline(current, 0)
        else:
            super().keyPressEvent(event)
    
    def delete_selected_outline(self):
        """Delete the selected outline and its children"""
        item = self.currentItem()
        if item:
            parent = item.parent()
            if parent:
                parent.removeChild(item)
            else:
                index = self.indexOfTopLevelItem(item)
                self.takeTopLevelItem(index)
            
            # Signal to update the PDF's outline structure
            main_window = self.get_main_window()
            if main_window:
                main_window.update_outline_structure()
    
    def edit_outline(self, item, column):
        """Edit the title of an outline item"""
        if item:
            # Instead of in-place editing, use a dialog
            current_title = item.text(0)
            main_window = self.get_main_window()
            
            if main_window:
                new_title, ok = QInputDialog.getText(main_window, "Edit Outline", 
                                                   "Outline Title:", 
                                                   text=current_title)
                if ok and new_title:
                    item.setText(0, new_title)
                    main_window.update_outline_structure()
                    main_window.sort_outlines_by_page(silent=True)
    
    def show_context_menu(self, position):
        """Show context menu for outline items"""
        item = self.itemAt(position)
        main_window = self.get_main_window()
        if not main_window:
            return
            
        menu = QMenu()
        add_action = menu.addAction("Add Outline")
        
        if item:
            add_child_action = menu.addAction("Add Child Outline")
            edit_action = menu.addAction("Edit")
            delete_action = menu.addAction("Delete")
            
            action = menu.exec_(self.mapToGlobal(position))
            
            if action == add_child_action:
                title, ok = QInputDialog.getText(self, "Add Child Outline", "Outline Title:")
                if ok and title:
                    page_num = main_window.pdf_viewer.current_page
                    child = QTreeWidgetItem(item, [title])
                    child.setData(0, Qt.UserRole, page_num)
                    item.setExpanded(True)
                    
                    # Update structure and sort
                    main_window.update_outline_structure()
                    main_window.sort_outlines_by_page(silent=True)
                    
                    # Find and select the new item
                    main_window.find_and_select_item_by_title_and_page(item, title, page_num)
            
            elif action == edit_action:
                self.edit_outline(item, 0)
            
            elif action == delete_action:
                self.delete_selected_outline()
                
            elif action == add_action:
                title, ok = QInputDialog.getText(self, "Add Outline", "Outline Title:")
                if ok and title:
                    page_num = main_window.pdf_viewer.current_page
                    main_window.add_outline(title, page_num)
        else:
            action = menu.exec_(self.mapToGlobal(position))
            
            if action == add_action:
                title, ok = QInputDialog.getText(self, "Add Outline", "Outline Title:")
                if ok and title:
                    page_num = main_window.pdf_viewer.current_page
                    main_window.add_outline(title, page_num)


class PDFBookmarker(QMainWindow):
    """Main application window"""
    def __init__(self):
        super().__init__()
        self.doc = None
        self.current_file = None
        
        self.init_ui()
        
        # Install event filter for keyboard navigation
        self.installEventFilter(self)
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Bookmaker")
        self.setGeometry(100, 100, 1000, 800)
        
        # Create menu bar
        self.create_menu_bar()
        
        # Main widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # Main layout
        main_layout = QHBoxLayout(main_widget)
        
        # Create a splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # Outline panel
        self.outline_tree = OutlineTreeWidget()
        self.outline_tree.outline_selected.connect(self.go_to_outline_page)
        self.outline_tree.setFocus()  # Set initial focus to outline tree
        splitter.addWidget(self.outline_tree)
        
        # PDF viewer
        self.pdf_viewer = PDFViewer()
        splitter.addWidget(self.pdf_viewer)
        
        # Set initial sizes
        splitter.setSizes([200, 800])
        
        main_layout.addWidget(splitter)
        
        self.show()
    
    def create_menu_bar(self):
        """Create the application menu bar"""
        menu_bar = self.menuBar()
        
        # File menu
        file_menu = menu_bar.addMenu("File")
        
        open_action = QAction("Open", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence.Save)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Edit menu
        edit_menu = menu_bar.addMenu("Edit")
        
        sort_action = QAction("Sort Outlines by Page", self)
        sort_action.triggered.connect(self.sort_outlines_by_page)
        edit_menu.addAction(sort_action)
        
        # Debug menu
        debug_menu = menu_bar.addMenu("Debug")
        
        show_outlines_action = QAction("Show Outline Details", self)
        show_outlines_action.triggered.connect(self.show_outline_details)
        debug_menu.addAction(show_outlines_action)
        
        reload_outlines_action = QAction("Reload Outlines", self)
        reload_outlines_action.triggered.connect(self.reload_outlines)
        debug_menu.addAction(reload_outlines_action)
        
        # View menu (macOS style)
        view_menu = menu_bar.addMenu("View")
        
        zoom_in_action = QAction("Zoom In", self)
        zoom_in_action.setShortcut("Cmd++" if sys.platform == 'darwin' else "Ctrl++")
        zoom_in_action.triggered.connect(lambda: self.pdf_viewer.zoom_in())
        view_menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("Zoom Out", self)
        zoom_out_action.setShortcut("Cmd+-" if sys.platform == 'darwin' else "Ctrl+-")
        zoom_out_action.triggered.connect(lambda: self.pdf_viewer.zoom_out())
        view_menu.addAction(zoom_out_action)
        
        fit_width_action = QAction("Fit to Width", self)
        fit_width_action.setShortcut("Cmd+0" if sys.platform == 'darwin' else "Ctrl+0")
        fit_width_action.triggered.connect(lambda: self.pdf_viewer.toggle_fit_mode())
        view_menu.addAction(fit_width_action)
        
        view_menu.addSeparator()
        
        next_page_action = QAction("Next Page", self)
        next_page_action.setShortcut(Qt.Key_Right)
        next_page_action.triggered.connect(lambda: self.pdf_viewer.next_page())
        view_menu.addAction(next_page_action)
        
        prev_page_action = QAction("Previous Page", self)
        prev_page_action.setShortcut(Qt.Key_Left)
        prev_page_action.triggered.connect(lambda: self.pdf_viewer.prev_page())
        view_menu.addAction(prev_page_action)
    
    def open_file(self):
        """Open a PDF file"""
        # Use native dialog on macOS for better user experience
        options = QFileDialog.Options()
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF File", "", "PDF Files (*.pdf)", options=options
        )
        
        if file_path:
            self.current_file = file_path
            if self.pdf_viewer.load_document(file_path):
                self.setWindowTitle(f"Bookmaker - {os.path.basename(file_path)}")
                self.load_outlines()
                # Set focus to outline tree after loading
                self.outline_tree.setFocus()
    
    def save_file(self):
        """Save the PDF with updated outlines"""
        if not self.pdf_viewer.doc:
            return
            
        try:
            self.update_outline_structure()
            self.pdf_viewer.doc.save(self.current_file, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)
            QMessageBox.information(self, "Success", "PDF saved with updated outlines.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save PDF: {str(e)}")
    
    def load_outlines(self):
        """Load outlines from the PDF document"""
        self.outline_tree.clear()
        
        if not self.pdf_viewer.doc:
            return
            
        try:
            toc = self.pdf_viewer.doc.get_toc()
            if not toc:
                # Handle case where PDF has no outlines
                QMessageBox.information(self, "Information", "This PDF has no existing outlines. You can add new ones.")
                return
            
            print(f"Loading {len(toc)} outline entries from PDF...")
            # Print the first few entries for debugging
            for i, entry in enumerate(toc[:min(10, len(toc))]):
                print(f"Entry {i}: {entry}")
            if len(toc) > 10:
                print(f"... and {len(toc) - 10} more entries")
                
            # Process outlines recursively
            processed = self.process_outlines(toc, None, 0)
            print(f"Processed {processed} entries")
            
            # Log the number of items loaded into the tree
            count = self.count_tree_items(self.outline_tree.invisibleRootItem())
            print(f"Loaded {count} items into outline tree")
            
            # Sort outlines by page number
            self.sort_outlines_by_page(silent=True)
            
            # Select the first outline if available
            if self.outline_tree.topLevelItemCount() > 0:
                self.outline_tree.setCurrentItem(self.outline_tree.topLevelItem(0))
        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Error loading outlines: {str(e)}\nYou can still add new outlines.")
            print(f"Exception in load_outlines: {e}")
    
    def count_tree_items(self, parent_item):
        """Count the total number of items in the tree recursively"""
        count = parent_item.childCount()
        for i in range(parent_item.childCount()):
            count += self.count_tree_items(parent_item.child(i))
        return count
    
    def process_outlines(self, outlines, parent_item, level):
        """Process outlines recursively and add them to the tree"""
        if not outlines:
            return 0
            
        i = 0
        while i < len(outlines):
            try:
                outline = outlines[i]
                
                if len(outline) < 3:
                    # Skip malformed outline entries but log them
                    print(f"Skipping malformed outline entry: {outline}")
                    i += 1
                    continue
                
                # Check if this outline belongs to the current level
                if outline[0] == level + 1:
                    # Create a new item
                    title = outline[1]
                    
                    # Handle potentially invalid page numbers
                    try:
                        page_num = max(0, outline[2] - 1)  # Convert from 1-indexed to 0-indexed, ensure >= 0
                        # Ensure page number is within document bounds
                        if page_num >= self.pdf_viewer.total_pages:
                            page_num = self.pdf_viewer.total_pages - 1
                    except (TypeError, ValueError):
                        # If page number is invalid, default to first page
                        page_num = 0
                    
                    if parent_item:
                        item = QTreeWidgetItem(parent_item, [title])
                    else:
                        item = QTreeWidgetItem(self.outline_tree, [title])
                    
                    item.setData(0, Qt.UserRole, page_num)
                    
                    # Process children
                    j = i + 1
                    if j < len(outlines) and outlines[j][0] > level + 1:
                        next_pos = self.process_outlines(outlines[j:], item, level + 1)
                        i = j + next_pos
                    else:
                        i += 1
                else:
                    # This entry belongs to a different level, so return to parent
                    break
            except Exception as e:
                print(f"Error processing outline entry: {e}")
                # Skip problematic entries
                i += 1
                
        return i
    
    def update_outline_structure(self):
        """Update the PDF's outline structure from the tree widget"""
        if not self.pdf_viewer.doc:
            return
            
        try:
            toc = []
            self.build_toc(self.outline_tree.invisibleRootItem(), toc, 1)
            
            if toc:
                try:
                    self.pdf_viewer.doc.set_toc(toc)
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to update PDF outline structure: {str(e)}")
        except Exception as e:
            QMessageBox.warning(self, "Update Error", f"Error building outline structure: {str(e)}")
    
    def build_toc(self, parent_item, toc, level):
        """Build table of contents structure recursively"""
        for i in range(parent_item.childCount()):
            item = parent_item.child(i)
            title = item.text(0)
            page_num = item.data(0, Qt.UserRole)
            
            # Add 1 to convert from 0-indexed to 1-indexed page numbers
            toc.append([level, title, page_num + 1])
            
            # Process children
            if item.childCount() > 0:
                self.build_toc(item, toc, level + 1)
    
    def add_outline(self, title, page_num):
        """Add a new outline to the tree"""
        # Create the new item
        item = QTreeWidgetItem(self.outline_tree, [title])
        item.setData(0, Qt.UserRole, page_num)
        
        # Sort outlines to ensure the new item is in the right place
        self.sort_outlines_by_page(silent=True)
        
        # Find the item after sorting and select it
        for i in range(self.outline_tree.topLevelItemCount()):
            top_item = self.outline_tree.topLevelItem(i)
            if self.find_and_select_item_by_title_and_page(top_item, title, page_num):
                break
        
        self.outline_tree.setFocus()  # Set focus to the outline tree
        self.update_outline_structure()
    
    def find_and_select_item_by_title_and_page(self, item, title, page_num):
        """Find and select an item by its title and page number"""
        # Check if this is the item we're looking for
        if item.text(0) == title and item.data(0, Qt.UserRole) == page_num:
            self.outline_tree.setCurrentItem(item)
            return True
            
        # Check children
        for i in range(item.childCount()):
            if self.find_and_select_item_by_title_and_page(item.child(i), title, page_num):
                return True
                
        return False
    
    def go_to_outline_page(self, page_num):
        """Go to the page specified by an outline"""
        self.pdf_viewer.go_to_page(page_num)
    
    def sort_outlines_by_page(self, silent=False):
        """Sort outlines by page number"""
        if self.outline_tree.topLevelItemCount() == 0:
            return
            
        # Sort top-level items
        self._sort_items_by_page(self.outline_tree.invisibleRootItem())
        
        # Update the PDF structure
        self.update_outline_structure()
        
        # Refresh the tree view
        self.outline_tree.update()
        
        # Notify user if not silent
        if not silent:
            QMessageBox.information(self, "Sort Complete", "Outlines have been sorted by page number.")
    
    def _sort_items_by_page(self, parent_item):
        """Sort child items of parent by page number recursively"""
        # Get all children
        items = []
        for i in range(parent_item.childCount()):
            items.append(parent_item.child(i))
        
        # Sort children by page number
        items.sort(key=lambda item: item.data(0, Qt.UserRole))
        
        # Remove all children
        while parent_item.childCount() > 0:
            parent_item.removeChild(parent_item.child(0))
        
        # Add sorted children back
        for item in items:
            if isinstance(parent_item, QTreeWidgetItem):
                parent_item.addChild(item)
            else:
                self.outline_tree.addTopLevelItem(item)
            
            # Sort children recursively
            if item.childCount() > 0:
                self._sort_items_by_page(item)
    
    def eventFilter(self, obj, event):
        """Event filter for keyboard navigation"""
        if event.type() == event.KeyPress:
            if event.key() == Qt.Key_Up or event.key() == Qt.Key_Down:
                # Always direct up/down keys to the outline tree
                self.outline_tree.setFocus()
                self.outline_tree.keyPressEvent(event)
                return True
            elif event.key() == Qt.Key_Left or event.key() == Qt.Key_Right:
                # Always direct left/right keys to the PDF viewer
                self.pdf_viewer.keyPressEvent(event)
                return True
        return super().eventFilter(obj, event)

    def show_outline_details(self):
        """Display detailed information about the PDF outlines for debugging"""
        if not self.pdf_viewer.doc:
            QMessageBox.warning(self, "Warning", "No PDF document is open.")
            return
            
        try:
            toc = self.pdf_viewer.doc.get_toc()
            
            if not toc:
                QMessageBox.information(self, "Information", "This PDF has no outlines.")
                return
                
            # Create a detailed message
            details = f"PDF: {os.path.basename(self.current_file)}\n"
            details += f"Total outline entries: {len(toc)}\n"
            details += f"Total pages in document: {self.pdf_viewer.total_pages}\n\n"
            
            details += "First 20 outline entries:\n"
            for i, entry in enumerate(toc[:min(20, len(toc))]):
                details += f"{i}: {entry}\n"
                
            if len(toc) > 20:
                details += f"... and {len(toc) - 20} more entries\n"
                
            # Show the details in a message box
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Outline Details")
            msg_box.setIcon(QMessageBox.Information)
            msg_box.setText("PDF Outline Information")
            msg_box.setDetailedText(details)
            msg_box.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to get outline details: {str(e)}")
            
    def reload_outlines(self):
        """Reload outlines from the PDF document"""
        if not self.pdf_viewer.doc:
            QMessageBox.warning(self, "Warning", "No PDF document is open.")
            return
            
        # Clear and reload
        self.load_outlines()
        QMessageBox.information(self, "Information", "Outlines have been reloaded.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PDFBookmarker()
    sys.exit(app.exec_()) 