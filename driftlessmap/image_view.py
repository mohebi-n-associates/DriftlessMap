
import cv2
import copy
import numpy as np
from .busy_cursor import busy_cursor
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import (
    QObject,
    QSize,
    Qt,
    pyqtSignal,
)

from .image_stacks import ImageStacks
from .image_reader import (
    MAX_CHANNELS,
    EmbeddedImageReader,
    source_selection,
    valid_pixel_size,
)
from .widgets_utils import ChannelSelector
from .image_curves import CurveWidget
from .utils import (
    make_color_lut,
    get_corner_line_from_rect,
    rotate,
    get_tb_size,
    read_qss_file,
)
from .layer_validation import image_layer_matches
from .resources import resource_path



def _padded(values, fill):
    """A per-channel list extended to MAX_CHANNELS entries."""
    values = list(values)
    return values + [fill] * (MAX_CHANNELS - len(values))

class ImagePageController(QWidget):
    class SignalProxy(QObject):
        sigPageChanged = pyqtSignal(object)

    def __init__(self):
        self._sigprox = ImagePageController.SignalProxy()
        self.sig_page_changed = self._sigprox.sigPageChanged

        QWidget.__init__(self)

        # self.setStyleSheet(page_control_style)

        self.max_val = None

        self.page_slider = QSlider(Qt.Orientation.Horizontal)
        self.page_slider.setMinimum(0)
        self.page_slider.valueChanged.connect(self.slider_value_changed)

        self.page_label = QLabel()
        self.page_label.setFixedSize(50, 20)

        self.page_left_btn = QPushButton()
        self.page_left_btn.setIcon(QIcon(resource_path("icons/backward.svg")))
        self.page_left_btn.setIconSize(QSize(16, 16))
        self.page_left_btn.clicked.connect(self.left_btn_clicked)

        self.page_right_btn = QPushButton()
        self.page_right_btn.setIcon(QIcon(resource_path("icons/forward.svg")))
        self.page_right_btn.setIconSize(QSize(16, 16))
        self.page_right_btn.clicked.connect(self.right_btn_clicked)

        page_ctrl_layout = QHBoxLayout()
        page_ctrl_layout.setSpacing(0)
        page_ctrl_layout.setContentsMargins(10, 5, 10, 5)
        page_ctrl_layout.addWidget(self.page_left_btn)
        page_ctrl_layout.addSpacing(10)
        page_ctrl_layout.addWidget(self.page_slider)
        page_ctrl_layout.addSpacing(5)
        page_ctrl_layout.addWidget(self.page_label)
        page_ctrl_layout.addWidget(self.page_right_btn)

        self.setLayout(page_ctrl_layout)

    def set_val(self, val):
        self.page_slider.setValue(val)

    def set_max(self, val):
        self.max_val = val
        self.page_slider.setMaximum(val)

    def slider_value_changed(self):
        val = self.page_slider.value()
        self.page_label.setText(str(val))
        self.sig_page_changed.emit(val)

    def left_btn_clicked(self):
        val = self.page_slider.value() - 1
        if val < 0:
            val = 0
        self.set_val(val)

    def right_btn_clicked(self):
        val = self.page_slider.value() + 1
        if val > self.max_val:
            val = self.max_val
        self.set_val(val)


class ImageView(QObject):
    """
    A collection of user interface elements bound together:
        for histological images usage.

    When set data into this object, the full image file is needed.
    * the maximum channel number is 4, matching ZenBlue.
    * scene_wrap, scale_wrap, img_stacks, curve_widget, chn_widget_wrap
    * if image file is rgb, chn_widget_wrap will not show
    * curve change for rgb ---> hsv on brightness channel
    * curve change for not rgb ----> on the channel which is visible


    """
    class SignalProxy(QObject):
        imageChanged = pyqtSignal()  # id

    def __init__(self):
        self._sigprox = ImageView.SignalProxy()
        self.sig_image_changed = self._sigprox.imageChanged

        QObject.__init__(self)

        # define the initials
        self.image_file = None
        self.processing_img = None
        self.current_img = None
        self.current_scale = None
        # Pixel size (um at full resolution) the user entered; None uses the
        # file's own.
        self.pixel_size_override = None
        # The user said they do not know this image's pixel size.
        self.pixel_size_declined = False
        self._fine_rotation_base = None
        self._fine_rotation_angle = 0
        self.img_size = None
        self.tb_size = None
        self.color_lut_list = []
        self.original_lut_list = []
        self.scene_index = 0
        self.max_num_channels = MAX_CHANNELS
        self.channel_visible = [False] * MAX_CHANNELS
        self.channel_color = [None] * MAX_CHANNELS
        self.color_combo_index = [-1] * MAX_CHANNELS

        self.side_lines = None
        self.corner_points = None
        self.volume_img = None
        self.display_img_index = 0

        # scene control
        sidebar_button_style = read_qss_file('qss/side_bar.qss')
        self.check_scenes = QPushButton('Load ALL Scenes')
        self.check_scenes.setStyleSheet(sidebar_button_style)
        self.check_scenes.setCheckable(True)
        self.scene_slider = QSlider(Qt.Orientation.Horizontal)
        self.scene_slider.setMinimum(0)
        self.scene_slider.setValue(0)
        self.scene_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.scene_slider.setTickInterval(1)
        self.scene_slider.valueChanged.connect(self.scene_index_changed)
        self.scene_label = QLabel('0/ 0')
        self.scene_wrap = QFrame()
        # self.scene_wrap.setFixedWidth(290)
        scene_wrap_layout = QHBoxLayout(self.scene_wrap)
        # scene_wrap_layout.setContentsMargins(0, 0, 0, 0)
        # scene_wrap_layout.setSpacing(5)
        scene_wrap_layout.addWidget(QLabel('Scene: '))
        scene_wrap_layout.addWidget(self.scene_slider)
        scene_wrap_layout.addWidget(self.scene_label)
        # self.scene_wrap.setVisible(False)

        # scale control
        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setMinimum(1)
        self.scale_slider.setMaximum(100)
        self.scale_slider.setValue(10)
        self.scale_slider.setSingleStep(10)
        self.scale_slider.setTickInterval(10)
        self.scale_slider.valueChanged.connect(self.scale_value_changed)
        self.scale_slider.sliderReleased.connect(self.scale_slider_released)
        self.scale_label = QLabel('{}%'.format(10))
        self.scale_wrap = QFrame()
        scale_wrap_layout = QHBoxLayout(self.scale_wrap)
        scale_wrap_layout.addWidget(QLabel('Scale: '))
        scale_wrap_layout.addWidget(self.scale_slider)
        scale_wrap_layout.addWidget(self.scale_label)

        # image stacks
        self.img_stacks = ImageStacks()
        self.img_stacks.channel_visible = self.channel_visible

        # scene control
        self.page_ctrl = ImagePageController()
        self.page_ctrl.setVisible(False)
        self.page_ctrl.sig_page_changed.connect(self.image_page_changed)

        # curve widget
        self.curve_widget = CurveWidget()
        self.curve_widget.setEnabled(False)
        self.curve_widget.setFixedHeight(280)
        self.curve_widget.sig_table_changed.connect(self.image_curve_changed)
        self.curve_widget.sig_reset.connect(self.image_curve_reset)
        self.curve_widget.sig_line_type_changed.connect(self.image_curve_type_changed)

        # channel buttons
        self.chn_widget_wrap = QFrame()
        self.chn_widget_wrap.setStyleSheet('QFrame{border: 1px solid #747a80; border-radius: 5px;}')
        chn_widget_layout = QGridLayout(self.chn_widget_wrap)
        self.chn_widget_list = []
        for i in range(self.max_num_channels):
            self.chn_widget_list.append(ChannelSelector())
            self.chn_widget_list[i].set_channel_index(i)
            self.chn_widget_list[i].sig_vis_channels.connect(self.set_channel_visible)
            self.chn_widget_list[i].sig_change_color.connect(self.channel_color_changed)
            chn_widget_layout.addWidget(self.chn_widget_list[i], i // 4, i % 4)
            self.chn_widget_list[i].setVisible(False)
        # self.chn_widget_wrap.setVisible(False)

        self.outer_frame = QFrame()
        outer_layout = QVBoxLayout(self.outer_frame)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(self.check_scenes)
        outer_layout.addWidget(self.scale_wrap)
        outer_layout.addWidget(self.scene_wrap)
        outer_layout.addWidget(self.curve_widget)
        outer_layout.addSpacing(10)
        outer_layout.addWidget(self.chn_widget_wrap)

    def set_data(self, image_file):
        if image_file.n_channels > self.max_num_channels:
            raise ValueError(
                'DriftlessMap supports at most {} image channels.'.format(
                    self.max_num_channels
                )
            )
        if self.image_file is not None:
            self.page_ctrl.setVisible(False)
            self.clear_image_stacks()
            self.curve_widget.reset_pressed()
            self.curve_widget.setEnabled(False)
            for i in range(self.image_file.n_channels):
                self.chn_widget_list[i].delete_item()
            for i in range(self.max_num_channels):
                self.channel_color[i] = None
                self.channel_visible[i] = False
                self.img_stacks.image_list[i].clear()
                self.chn_widget_list[i].setVisible(False)
            self.image_file = None
            self.color_lut_list.clear()
            self.original_lut_list.clear()
            self.curve_widget.line_type_combo.setCurrentIndex(0)

        self.image_file = image_file
        self._fine_rotation_base = None

        if self.image_file.n_pages > 1:
            self.page_ctrl.set_max(self.image_file.n_pages - 1)
            self.page_ctrl.setVisible(True)
            # A read-only view, not a copy: page sections of one TIFF share
            # its decoded stack (review F7 of 2.6.0), and every edit of the
            # stack (flips, rotations) makes a new array.
            self.volume_img = np.asarray(self.image_file.data['scene 0']).view()
            self.volume_img.flags.writeable = False
            init_page_number = int(0.5 * self.image_file.n_pages)
            self.page_ctrl.set_val(init_page_number)
            temp_data = self.volume_img[init_page_number, :, :].copy()
            temp_data = [temp_data]
            self.current_img = np.dstack(temp_data)
        else:
            self.volume_img = None
            self.current_img = copy.deepcopy(self.image_file.data['scene 0'])

        self.current_scale = self.image_file.scale['scene 0']
        self.pixel_size_override = None
        self.pixel_size_declined = False

        if self.image_file.n_scenes != 1:
            self.scene_slider.setMaximum(self.image_file.n_scenes - 1)
            self.scene_label.setText('1/{}'.format(self.image_file.n_scenes))
            self.scene_wrap.setVisible(True)
        else:
            self.scene_wrap.setVisible(False)

        # CZI files read at any scale; pyramidal TIFFs at their stored levels.
        self.scale_wrap.setVisible(
            bool(self.image_file.is_czi or getattr(self.image_file, 'has_levels', False)))

        # set data to curves
        self.set_curve_widgets()  # get reasonable table
        self.set_channel_widgets()  # get initial color_lut_list for each layer

        # set data to image stacks
        self.set_data_to_img_stacks()
        self.get_corner_and_lines()

    def set_channel_widgets(self):
        # set color and names to channels
        self.chn_widget_wrap.setVisible(True)
        for i in range(self.image_file.n_channels):
            # get color look-up-table
            self.channel_color[i] = copy.deepcopy(self.image_file.hsv_colors[i])
            da_hsv_color = self.channel_color[i]
            da_lut = make_color_lut(da_hsv_color, self.image_file.level + 1)
            self.original_lut_list.append(da_lut)
            self.color_lut_list.append(da_lut)
            self.chn_widget_list[i].setVisible(True)
            self.chn_widget_list[i].vis_btn.setText(self.image_file.channel_name[i])
            self.chn_widget_list[i].add_item(self.channel_color[i])
            self.channel_visible[i] = True
            self.color_combo_index[i] = self.chn_widget_list[i].color_combo.currentIndex()

    def set_curve_widgets(self):
        self.curve_widget.setEnabled(True)
        img_layers = self.current_img.copy()
        self.curve_widget.set_data(img_layers, self.image_file.rgb_colors, self.image_file.level)

    def channel_color_changed(self, col, ind):
        da_lut = make_color_lut(col, self.curve_widget.gray_max + 1)
        self.original_lut_list[ind] = da_lut.copy()
        self.color_lut_list[ind] = da_lut[self.curve_widget.table_output[ind], :]
        self.img_stacks.image_list[ind].setLevels(levels=(0, self.image_file.level))
        self.img_stacks.image_list[ind].setLookupTable(self.color_lut_list[ind])
        self.channel_color[ind] = col
        self.curve_widget.curve_plot.change_hist_color(col, ind)
        self.color_combo_index[ind] = self.chn_widget_list[ind].color_combo.currentIndex()

    def set_channel_visible(self, vis, ind):
        if np.sum(self.channel_visible) == 1:
            vis_layer_ind = np.where(np.ravel(self.channel_visible))[0][0]
            if vis_layer_ind == ind:
                return
        self.channel_visible[ind] = vis
        self.img_stacks.image_list[ind].setVisible(vis)
        self.curve_widget.set_channel_enable(ind, vis)

    def channel_selector_reset(self):
        for i in range(self.image_file.n_channels):
            self.chn_widget_list[i].vis_btn.setChecked(False)
            self.chn_widget_list[i].vis = True
            self.chn_widget_list[i].set_checked(False)
            self.channel_visible[i] = True

    def set_data_and_size(self, img_data):
        self.img_stacks.set_data(img_data)
        self.img_size = img_data.shape[:2]
        rect = (0, 0, self.img_size[1], self.img_size[0])
        self.corner_points, self.side_lines = get_corner_line_from_rect(rect)
        self.img_stacks.image_dict['tri_pnts'].set_range(self.img_size[1], self.img_size[0])
        self.tb_size = get_tb_size(self.img_size)

    def set_data_to_img_stacks(self):
        self.set_data_and_size(self.current_img)
        self.img_stacks.set_lut(self.color_lut_list, self.curve_widget.gray_max)

    def get_corner_and_lines(self):
        rect = (0, 0, self.img_size[1], self.img_size[0])
        self.corner_points, self.side_lines = get_corner_line_from_rect(rect)
        self.refresh_scale_bar()
        self.sig_image_changed.emit()

    def full_resolution_pixel_size(self):
        """``(um per full-resolution pixel, source)`` or ``(None, None)``.

        ``source`` is "entered" for a size the user set, else "file".
        """
        if self.pixel_size_override is not None:
            return self.pixel_size_override, "entered"
        size = valid_pixel_size(getattr(self.image_file, 'scaling_val', None))
        return (size, "file") if size is not None else (None, None)

    def pixel_size_um(self):
        """Micrometres per pixel of the displayed raster, or None."""
        size, _ = self.full_resolution_pixel_size()
        if size is None:
            return None
        return size / self._current_scale_value()

    def set_pixel_size(self, size_um):
        """Use ``size_um`` per full-resolution pixel (None: the file's)."""
        self.pixel_size_override = valid_pixel_size(size_um)
        self.refresh_scale_bar()

    def refresh_scale_bar(self):
        self.img_stacks.scale_bar.set_unit(
            self.pixel_size_um() if self.image_file is not None else None)

    def source_selection(self):
        """The page, scene and fixed planes of the file the raster shows, for
        the registration fingerprint; None for a single image."""
        if self.image_file is None:
            return None
        if isinstance(self.image_file, EmbeddedImageReader):
            return self.image_file.source_selection
        return source_selection(self.image_file.n_pages, self.display_img_index,
                                self.image_file.n_scenes, self.scene_slider.value(),
                                getattr(self.image_file, 'fixed_axes', None))

    def image_page_changed(self, page_number):
        self.display_img_index = page_number
        temp_data = self.volume_img[page_number, :, :].copy()
        temp_data = [temp_data]
        self.current_img = np.dstack(temp_data)
        self.img_stacks.set_data(self.current_img)

    def scene_index_changed(self):
        if self.image_file is None:
            return
        scene_index = self.scene_slider.value()
        self.scene_label.setText('{}/{}'.format(scene_index + 1, self.image_file.n_scenes))
        with busy_cursor():
            self.clear_image_stacks()
            if 'scene {}'.format(scene_index) not in list(self.image_file.data.keys()):
                scale = self.scale_slider.value()
                scale_val = scale * 0.01
                self.image_file.read_data(scale_val, scene_index=scene_index)
            self.current_img = copy.deepcopy(self.image_file.data['scene {}'.format(scene_index)])
            self._fine_rotation_base = None
            self.current_scale = self.image_file.scale['scene {}'.format(scene_index)]

            if self.current_scale != self.scale_slider.value() * 0.01:
                self.scale_slider.setValue(int(round(self.current_scale * 100)))

            self.img_size = self.current_img.shape[:2]
            for i in range(self.image_file.n_channels):
                self.img_stacks.image_list[i].clear()
            self.img_stacks.image_dict['tri_pnts'].set_range(self.img_size[1], self.img_size[0])

            self.channel_selector_reset()
            self.curve_widget.curve_plot.reset_plot()

            self.img_stacks.set_data(self.current_img)
            self.img_stacks.set_lut(self.original_lut_list, self.image_file.level)
            self.get_corner_and_lines()
            self.set_curve_widgets()
            # reset gamma and channels and black/white slider

    def scale_value_changed(self):
        scale = self.scale_slider.value()
        self.scale_label.setText('{}%'.format(scale))

    def scale_slider_released(self):
        if self.image_file is None:
            return
        if self.image_file.is_czi or getattr(self.image_file, 'has_levels', False):
            self.clear_image_stacks()
            scale = self.scale_slider.value()
            scale_val = scale * 0.01
            scene_index = self.scene_slider.value()
            with busy_cursor():
                self.image_file.read_data(scale_val, scene_index)
                self.current_img = copy.deepcopy(self.image_file.data['scene %d' % scene_index])
                self.current_scale = self.image_file.scale['scene {}'.format(scene_index)]
                if not self.image_file.is_czi:
                    # Snap to the pyramid level that was read.
                    self.scale_slider.blockSignals(True)
                    self.scale_slider.setValue(max(1, int(round(self.current_scale * 100))))
                    self.scale_slider.blockSignals(False)
                    self.scale_label.setText('{}%'.format(self.scale_slider.value()))

                self.img_size = self.current_img.shape[:2]
                for i in range(self.image_file.n_channels):
                    self.img_stacks.image_list[i].clear()
                self.img_stacks.image_dict['tri_pnts'].set_range(self.img_size[1], self.img_size[0])
                self.set_data_to_img_stacks()
                self.get_corner_and_lines()

    def image_curve_changed(self, ev):
        if self.current_img is None:
            return
        table = ev[0]
        ind = ev[1]
        lut_in = self.original_lut_list[ind].copy()
        self.color_lut_list[ind] = lut_in[table, :]
        self.img_stacks.image_list[ind].setLookupTable(self.color_lut_list[ind])
        # table = table.astype(int)
        # if self.image_file.pixel_type == 'rgb24':
        #     da_img = cv2.LUT(self.current_img.astype('uint8'), table)
        #     self.img_stacks.set_data(da_img)
        # else:
        #     for i in range(self.image_file.n_channels):
        #         if self.channel_visible[i]:
        #             lut_in = self.color_lut_list[i].copy()
        #             self.color_lut_list[i] = lut_in[table, :]
        #             self.img_stacks.image_list[i].setLookupTable(self.color_lut_list[i])

    def image_curve_type_changed(self):
        """
        signal function after change line type
        set to the original 2 points linear type
        """
        if self.image_file is None:
            return
        for i in range(self.image_file.n_channels):
            self.img_stacks.image_list[i].setLookupTable(self.original_lut_list[i])

    def image_curve_reset(self):
        """
        signal function after press button 'Reset'
        """
        for i in range(self.image_file.n_channels):
            self.channel_color[i] = self.image_file.hsv_colors[i]
        for i in range(self.image_file.n_channels):
            self.chn_widget_list[i].color_combo.setCurrentIndex(
                len(self.chn_widget_list[i].color_combo.hsv_color_list) - 1)
            self.curve_widget.curve_plot.change_hist_color(self.channel_color[i], i)
            self.img_stacks.image_list[i].setLookupTable(self.original_lut_list[i])
        self.color_lut_list = self.original_lut_list.copy()

    def get_img_ctrl_data(self):
        lut_points_data = []
        for i in range(self.current_img.shape[2]):
            lut_points_data.append(self.curve_widget.curve_plot.lut_points[i].data['pos'].copy())

        source_metadata = {
                'display_name': self.image_file.file_name_list[
                    min(self.scene_slider.value(), len(self.image_file.file_name_list) - 1)
                ] if self.image_file.file_name_list else 'histology',
                'is_czi': self.image_file.is_czi,
                'is_rgb': self.image_file.is_rgb,
                'pixel_type': self.image_file.pixel_type,
                'level': self.image_file.level,
                'n_channels': self.image_file.n_channels,
                'data_type': self.image_file.data_type,
                'n_scenes': self.image_file.n_scenes,
                'n_pages': self.image_file.n_pages,
                'scaling_val': self.image_file.scaling_val,
                'rgb_colors': self.image_file.rgb_colors,
                'hsv_colors': self.image_file.hsv_colors,
                'channel_name': self.image_file.channel_name,
                'gamma_val': self.image_file.gamma_val,
                'image_scale': self._current_scale_value(),
                'source_selection': self.source_selection(),
        }
        data = {'current_img': self.current_img,
                'processing_img': self.processing_img,
                'current_scene': self.scene_slider.value(),
                'current_page': self.display_img_index,
                # Chosen plane of each fixed TIFF axis (e.g. T); absent in
                # older files, meaning the first plane.
                'plane_selection': dict(getattr(self.image_file, 'fixed_axes', {}) or {}),
                # ``current_scale`` is the scale slider percentage kept for
                # older readers; ``image_scale`` is the fraction of full
                # resolution the active raster was read at.
                'current_scale': self.scale_slider.value(),
                'image_scale': self._current_scale_value(),
                # A pixel size the user entered (um at full resolution);
                # absent in older files, meaning the file's own.
                'pixel_size_um': self.pixel_size_override,
                'source_metadata': source_metadata,
                'channel_color': self.channel_color,
                'channel_visible': self.channel_visible,
                'color_combo_index': self.color_combo_index,
                'original_lut_list': self.original_lut_list,
                'color_lut_list': self.color_lut_list,
                'gamma_vals': self.curve_widget.gamma,
                'table_output': self.curve_widget.table_output,
                'original_table': self.curve_widget.original_table,
                'line_type': self.curve_widget.line_type,
                'hist_data': self.curve_widget.curve_plot.hist_data,
                'lut_points_data': lut_points_data}
        return data

    def _current_scale_value(self):
        try:
            scale = float(self.current_scale)
        except (TypeError, ValueError):
            return 1.0
        return scale if np.isfinite(scale) and scale > 0 else 1.0

    def _restored_scale(self, img_ctrl_data):
        """Return the raster scale as a fraction of full resolution.

        Projects before 1.4.9 stored only the slider percentage under
        ``current_scale``; for those the reader's own scale for the scene is
        authoritative, because it describes the pixels actually loaded.
        """
        saved = img_ctrl_data.get('image_scale')
        try:
            saved = float(saved)
        except (TypeError, ValueError):
            saved = None
        if saved is not None and np.isfinite(saved) and saved > 0:
            return saved
        scene_key = 'scene {}'.format(self.scene_slider.value())
        scales = getattr(self.image_file, 'scale', {}) or {}
        return float(scales.get(scene_key, scales.get('scene 0', 1.0)))

    def load_img_ctrl_data(self, img_ctrl_data):
        self.current_img = img_ctrl_data['current_img']
        self.current_scale = self._restored_scale(img_ctrl_data)
        self.pixel_size_override = valid_pixel_size(img_ctrl_data.get('pixel_size_um'))
        # Projects before 2.0 saved four-element lists.
        self.channel_color = _padded(img_ctrl_data['channel_color'], None)
        self.color_combo_index = _padded(img_ctrl_data['color_combo_index'], -1)
        saved_channel_visible = img_ctrl_data.get(
            'channel_visible', [True] * self.image_file.n_channels
        )
        self.processing_img = img_ctrl_data['processing_img']
        self.display_img_index = int(img_ctrl_data.get('current_page', 0))
        if self.image_file.n_pages > 1:
            page = min(self.display_img_index, self.image_file.n_pages - 1)
            self.page_ctrl.page_slider.blockSignals(True)
            self.page_ctrl.page_slider.setValue(page)
            self.page_ctrl.page_label.setText(str(page))
            self.page_ctrl.page_slider.blockSignals(False)
        # set data
        # self.scene_wrap.setVisible(False)

        self.scene_slider.blockSignals(True)
        self.scene_slider.setValue(img_ctrl_data['current_scene'])
        self.scene_label.setText('{}/{}'.format(img_ctrl_data['current_scene'] + 1, self.image_file.n_scenes))
        self.scene_slider.blockSignals(False)

        self.curve_widget.gamma = _padded(img_ctrl_data['gamma_vals'], 1)
        self.curve_widget.table_output = img_ctrl_data['table_output']
        self.curve_widget.original_table = img_ctrl_data['original_table']
        self.curve_widget.line_type = img_ctrl_data['line_type']

        self.curve_widget.line_type_combo.blockSignals(True)
        self.curve_widget.line_type_combo.setCurrentText(self.curve_widget.line_type)
        self.curve_widget.line_type_combo.blockSignals(False)

        self.curve_widget.curve_plot.line_type = self.curve_widget.line_type
        self.curve_widget.curve_plot.set_data(img_ctrl_data['hist_data'], self.image_file.rgb_colors,
                                              self.image_file.level)

        for i in range(self.image_file.n_channels):
            self.curve_widget.curve_plot.change_hist_color(self.channel_color[i], i)
            self.curve_widget.curve_plot.set_lut_line(self.curve_widget.table_output[i], i)
            self.curve_widget.curve_plot.set_lut_points(img_ctrl_data['lut_points_data'][i], i)

        for i in range(self.image_file.n_channels):
            self.curve_widget.curve_plot.set_enable(i, True)
        self.curve_widget.set_enable_induced_slider()

        self.original_lut_list = img_ctrl_data['original_lut_list']
        self.color_lut_list = img_ctrl_data['color_lut_list']

        for i in range(self.image_file.n_channels):
            self.chn_widget_list[i].blockSignals(True)
            self.chn_widget_list[i].setVisible(True)
            channel_visible = bool(saved_channel_visible[i])
            self.chn_widget_list[i].vis_btn.setChecked(not channel_visible)
            self.chn_widget_list[i].set_checked(not channel_visible)
            self.chn_widget_list[i].vis_btn.setText(self.image_file.channel_name[i])
            self.chn_widget_list[i].color_combo.blockSignals(True)
            # The image's own colour swatch was added when the image loaded.
            self.chn_widget_list[i].color_combo.setCurrentIndex(self.color_combo_index[i])
            self.chn_widget_list[i].color_combo.blockSignals(False)
            self.channel_visible[i] = channel_visible
            self.img_stacks.image_list[i].setVisible(channel_visible)
            self.curve_widget.set_channel_enable(i, channel_visible)
            self.chn_widget_list[i].blockSignals(False)

        self.original_lut_list = img_ctrl_data['original_lut_list']
        self.color_lut_list = img_ctrl_data['color_lut_list']
        self.refresh_scale_bar()

        # self.set_data_and_size(self.processing_img)

    #
    def check_img_process_layer_data(self, layer_dict):
        if self.current_img is None or self.image_file is None:
            return False
        return image_layer_matches(
            layer_dict,
            self.current_img.shape[:2],
            expected_level=self.image_file.level,
            require_metadata=True,
        )

    def has_loaded_layer_the_same_size(self, layer_dict):
        if self.current_img is None:
            return False
        return image_layer_matches(layer_dict, self.current_img.shape[:2])

    def save_img_process_data(self):
        data = {'data': self.processing_img,
                'level': self.image_file.level,
                'size': self.img_size}
        return data

    # clear image stacks
    def clear_image_stacks(self):
        valid_keys = ['img-overlay', 'overlay_contour', 'img-mask', 'circle_follow', 'lasso_path', 'img-virus',
                      'img-contour', 'img-probe', 'img-cells', 'img-blob', 'img-drawing']

        for da_key in valid_keys:
            self.img_stacks.image_dict[da_key].clear()

    # image rotation
    def _after_geometry_change(self):
        self.clear_image_stacks()
        self.img_stacks.set_data(self.current_img)
        self.img_size = self.current_img.shape[:2]
        self.img_stacks.image_dict['tri_pnts'].set_range(self.img_size[1], self.img_size[0])
        self.tb_size = get_tb_size(self.img_size)
        # Emits ``sig_image_changed`` so landmarks and layers follow the
        # new geometry.
        self.get_corner_and_lines()

    def _transform_planes(self, operation):
        """Apply a 2-D operation to every channel and every stack page."""
        self._fine_rotation_base = None
        self.current_img = np.dstack(
            [operation(self.current_img[:, :, i]) for i in range(self.current_img.shape[2])]
        )
        if self.volume_img is not None:
            self.volume_img = np.stack([operation(page) for page in self.volume_img], axis=0)
        self._after_geometry_change()

    def image_vertical_flip(self):
        if self.image_file is None:
            return
        self._transform_planes(lambda plane: cv2.flip(plane, 0))

    def image_horizon_flip(self):
        if self.image_file is None:
            return
        self._transform_planes(lambda plane: cv2.flip(plane, 1))

    def image_90_rotate(self):
        if self.image_file is None:
            return
        self._transform_planes(lambda plane: cv2.rotate(plane, cv2.ROTATE_90_CLOCKWISE))

    def image_180_rotate(self):
        if self.image_file is None:
            return
        self._transform_planes(lambda plane: cv2.rotate(plane, cv2.ROTATE_180))

    def image_90_counter_rotate(self):
        if self.image_file is None:
            return
        self._transform_planes(
            lambda plane: cv2.rotate(plane, cv2.ROTATE_90_COUNTERCLOCKWISE)
        )

    def image_1_rotate(self, rotate_direction):
        """Rotate by one degree without compounding interpolation.

        Each step re-rotates the unrotated image by the accumulated angle, so
        repeated steps cost one resampling instead of one per step.
        """
        if self.image_file is None:
            return
        step = -1 if rotate_direction == 'clockwise' else 1
        if self._fine_rotation_base is None:
            self._fine_rotation_base = (
                self.current_img.copy(),
                None if self.volume_img is None else self.volume_img.copy(),
            )
            self._fine_rotation_angle = 0
        self._fine_rotation_angle += step
        base_img, base_volume = self._fine_rotation_base
        angle = self._fine_rotation_angle
        if base_volume is not None:
            self.volume_img = np.stack([rotate(page, angle) for page in base_volume], axis=0)
            self.current_img = np.dstack([self.volume_img[self.display_img_index]])
        else:
            self.current_img = np.dstack(
                [rotate(base_img[:, :, i], angle) for i in range(base_img.shape[2])]
            )
        self._after_geometry_change()

    # def clear_curve_widget(self):
