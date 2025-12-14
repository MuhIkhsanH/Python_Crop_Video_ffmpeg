import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import subprocess
import tempfile
import os
import platform

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Ocean Drift Color Palette
COLOR_DEEP_OCEAN = "#0a1929"
COLOR_OCEAN_BLUE = "#1976d2"
COLOR_LIGHT_WAVE = "#42a5f5"
COLOR_FOAM = "#b3e5fc"
COLOR_ACCENT = "#00b4d8"
COLOR_TEXT = "#e0f2f1"

WIDTH = 1400
HEIGHT = 800
TIMELINE_HEIGHT = 140
PREVIEW_HEIGHT = 360
PREVIEW_WIDTH = 640
CLIP_H = 60
ZOOM = 25  # px per detik

class VideoEditor(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.geometry(f"{WIDTH}x{HEIGHT}")
        self.title("Ocean Drift - Video Editor")
        self.configure(fg_color=COLOR_DEEP_OCEAN)

        self.video = None
        self.duration = 0
        self.playhead = 0
        self.clip = None
        self.drag_mode = None
        self.offset = 0
        self.canvas_scroll_x = 0
        self.is_playing = False

        self.setup_ui()

    def setup_ui(self):
        # ===== HEADER =====
        header = ctk.CTkFrame(self, fg_color=COLOR_OCEAN_BLUE, height=60)
        header.pack(fill="x", padx=0, pady=0)
        header.pack_propagate(False)

        title = ctk.CTkLabel(
            header,
            text="­ƒîè Ocean Drift - Video Editor",
            font=("Arial", 20, "bold"),
            text_color=COLOR_FOAM
        )
        title.pack(side="left", padx=20, pady=10)

        btn_open = ctk.CTkButton(
            header,
            text="­ƒôü Open Video",
            command=self.open_video,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_LIGHT_WAVE,
            text_color=COLOR_DEEP_OCEAN,
            font=("Arial", 12, "bold"),
            width=120
        )
        btn_open.pack(side="left", padx=10, pady=10)

        btn_play = ctk.CTkButton(
            header,
            text="ÔûÂ´©Å Play Preview (MPV)",
            command=self.play_preview_mpv,
            fg_color=COLOR_LIGHT_WAVE,
            hover_color=COLOR_FOAM,
            text_color=COLOR_DEEP_OCEAN,
            font=("Arial", 12, "bold"),
            width=180,
            state="disabled"
        )
        btn_play.pack(side="left", padx=10, pady=10)
        self.btn_play = btn_play

        btn_export = ctk.CTkButton(
            header,
            text="­ƒÆ¥ Export",
            command=self.export_video,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_LIGHT_WAVE,
            text_color=COLOR_DEEP_OCEAN,
            font=("Arial", 12, "bold"),
            width=120,
            state="disabled"
        )
        btn_export.pack(side="left", padx=10, pady=10)
        self.btn_export = btn_export

        self.time_display = ctk.CTkLabel(
            header,
            text="00:00 / 00:00",
            font=("Arial", 11, "bold"),
            text_color=COLOR_FOAM
        )
        self.time_display.pack(side="right", padx=20, pady=10)

        # ===== MAIN CONTAINER =====
        main = ctk.CTkFrame(self, fg_color=COLOR_DEEP_OCEAN)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # ===== PREVIEW SECTION =====
        preview_frame = ctk.CTkFrame(
            main,
            fg_color=COLOR_OCEAN_BLUE,
            border_color=COLOR_LIGHT_WAVE,
            border_width=2,
            corner_radius=10
        )
        preview_frame.pack(fill="both", expand=True, pady=(0, 10))

        preview_label = ctk.CTkLabel(
            preview_frame,
            text="PREVIEW (Current Frame)",
            font=("Arial", 10, "bold"),
            text_color=COLOR_FOAM
        )
        preview_label.pack(anchor="w", padx=15, pady=(10, 5))

        self.preview = ctk.CTkLabel(
            preview_frame,
            text="­ƒô╣ Pilih video untuk preview",
            width=PREVIEW_WIDTH,
            height=PREVIEW_HEIGHT,
            fg_color=COLOR_DEEP_OCEAN,
            text_color=COLOR_LIGHT_WAVE,
            font=("Arial", 14)
        )
        self.preview.pack(padx=15, pady=(0, 15))

        # ===== TIMELINE SECTION =====
        timeline_frame = ctk.CTkFrame(
            main,
            fg_color=COLOR_OCEAN_BLUE,
            border_color=COLOR_LIGHT_WAVE,
            border_width=2,
            corner_radius=10
        )
        timeline_frame.pack(fill="x", padx=0)

        timeline_label = ctk.CTkLabel(
            timeline_frame,
            text="TIMELINE",
            font=("Arial", 10, "bold"),
            text_color=COLOR_FOAM
        )
        timeline_label.pack(anchor="w", padx=15, pady=(10, 5))

        # Canvas Timeline
        canvas_wrapper = ctk.CTkFrame(timeline_frame, fg_color=COLOR_DEEP_OCEAN)
        canvas_wrapper.pack(fill="x", padx=15, pady=(0, 15))

        self.canvas = ctk.CTkCanvas(
            canvas_wrapper,
            height=TIMELINE_HEIGHT,
            bg=COLOR_DEEP_OCEAN,
            highlightthickness=0,
            cursor="hand2"
        )
        self.canvas.pack(fill="x")

        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<MouseWheel>", self.on_scroll)
        self.canvas.bind("<Button-4>", self.on_scroll)
        self.canvas.bind("<Button-5>", self.on_scroll)

    # ===== HELPER =====
    def sec_to_time(self, sec):
        mins = int(sec) // 60
        secs = int(sec) % 60
        return f"{mins:02d}:{secs:02d}"

    def t2x(self, t):
        return 50 + t * ZOOM - self.canvas_scroll_x

    def x2t(self, x):
        return max(0, min((x - 50 + self.canvas_scroll_x) / ZOOM, self.duration))

    def on_scroll(self, e):
        """Handle mouse wheel scroll untuk timeline"""
        if not self.video:
            return

        scroll_amount = 50
        if e.num == 5 or e.delta < 0:
            self.canvas_scroll_x = min(
                self.canvas_scroll_x + scroll_amount,
                max(0, self.duration * ZOOM - self.canvas.winfo_width())
            )
        else:
            self.canvas_scroll_x = max(0, self.canvas_scroll_x - scroll_amount)

        self.draw()

    # ===== MOTION =====
    def on_motion(self, e):
        if not self.video or not self.clip:
            return

        x1 = self.t2x(self.clip["start"])
        x2 = self.t2x(self.clip["end"])

        if abs(e.x - x1) < 8 or abs(e.x - x2) < 8:
            self.canvas.config(cursor="sb_h_double_arrow")
        elif x1 < e.x < x2:
            self.canvas.config(cursor="hand2")
        else:
            self.canvas.config(cursor="crosshair")

    # ===== VIDEO =====
    def open_video(self):
        path = filedialog.askopenfilename(
            filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov *.flv")]
        )
        if not path:
            return

        self.video = path
        self.canvas_scroll_x = 0
        self.is_playing = False

        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                path
            ]
            self.duration = float(subprocess.check_output(cmd))
            self.playhead = 0

            self.clip = {
                "start": 0,
                "end": min(10, self.duration)
            }

            self.btn_export.configure(state="normal")
            self.btn_play.configure(state="normal")
            self.update_preview()
            self.draw()

        except Exception as e:
            messagebox.showerror("Error", f"Gagal membaca video: {str(e)}")

    # ===== DRAWING =====
    def draw(self):
        self.canvas.delete("all")

        if not self.video:
            self.canvas.create_text(
                self.canvas.winfo_width() // 2,
                TIMELINE_HEIGHT // 2,
                text="­ƒôü Buka video untuk mulai editing",
                fill=COLOR_LIGHT_WAVE,
                font=("Arial", 12)
            )
            return

        # Timeline background
        self.canvas.create_rectangle(
            0, 0,
            self.canvas.winfo_width(), TIMELINE_HEIGHT,
            fill=COLOR_DEEP_OCEAN,
            outline=""
        )

        # Base timeline
        timeline_y = TIMELINE_HEIGHT // 2
        self.canvas.create_line(
            self.t2x(0), timeline_y,
            self.t2x(self.duration), timeline_y,
            fill=COLOR_LIGHT_WAVE,
            width=2
        )

        # Time markers
        interval = 5
        for i in range(0, int(self.duration) + 1, interval):
            x = self.t2x(i)
            if 0 <= x <= self.canvas.winfo_width():
                self.canvas.create_line(x, timeline_y - 8, x, timeline_y + 8, fill=COLOR_LIGHT_WAVE, width=1)
                self.canvas.create_text(x, timeline_y + 20, text=self.sec_to_time(i), fill=COLOR_FOAM, font=("Arial", 8))

        # Clip rectangle
        if self.clip:
            x1 = self.t2x(self.clip["start"])
            x2 = self.t2x(self.clip["end"])

            # Darken area outside clip
            self.canvas.create_rectangle(
                self.t2x(0), timeline_y - CLIP_H // 2,
                x1, timeline_y + CLIP_H // 2,
                fill="#0a0a0a",
                outline=""
            )

            self.canvas.create_rectangle(
                x2, timeline_y - CLIP_H // 2,
                self.t2x(self.duration), timeline_y + CLIP_H // 2,
                fill="#0a0a0a",
                outline=""
            )

            # Clip body
            self.canvas.create_rectangle(
                x1, timeline_y - CLIP_H // 2,
                x2, timeline_y + CLIP_H // 2,
                fill=COLOR_OCEAN_BLUE,
                outline=COLOR_ACCENT,
                width=3
            )

            # Fade gradient effect
            self.canvas.create_rectangle(
                x1, timeline_y - CLIP_H // 2,
                x1 + 12, timeline_y + CLIP_H // 2,
                fill=COLOR_LIGHT_WAVE,
                outline=""
            )

            self.canvas.create_rectangle(
                x2 - 12, timeline_y - CLIP_H // 2,
                x2, timeline_y + CLIP_H // 2,
                fill=COLOR_LIGHT_WAVE,
                outline=""
            )

            # Trim handles
            self.canvas.create_rectangle(
                x1 - 8, timeline_y - CLIP_H // 2 - 8,
                x1 + 8, timeline_y + CLIP_H // 2 + 8,
                fill=COLOR_ACCENT,
                outline=COLOR_FOAM,
                width=2
            )

            self.canvas.create_rectangle(
                x2 - 8, timeline_y - CLIP_H // 2 - 8,
                x2 + 8, timeline_y + CLIP_H // 2 + 8,
                fill=COLOR_ACCENT,
                outline=COLOR_FOAM,
                width=2
            )

            # Clip label
            clip_duration = self.clip["end"] - self.clip["start"]
            self.canvas.create_text(
                (x1 + x2) // 2,
                timeline_y,
                text=f"{clip_duration:.1f}s",
                fill=COLOR_FOAM,
                font=("Arial", 10, "bold")
            )

        # Playhead
        px = self.t2x(self.playhead)
        if -20 <= px <= self.canvas.winfo_width() + 20:
            self.canvas.create_polygon(
                px - 8, timeline_y - CLIP_H // 2 - 8,
                px + 8, timeline_y - CLIP_H // 2 - 8,
                px, timeline_y - CLIP_H // 2,
                fill=COLOR_ACCENT,
                outline=COLOR_FOAM,
                width=2
            )
            self.canvas.create_line(
                px, timeline_y - CLIP_H // 2, px, timeline_y + CLIP_H // 2 + 8,
                fill=COLOR_ACCENT,
                width=2
            )

    # ===== INTERACTION =====
    def click(self, e):
        if not self.video:
            return

        x1 = self.t2x(self.clip["start"])
        x2 = self.t2x(self.clip["end"])

        if abs(e.x - x1) < 8:
            self.drag_mode = "trim_l"
        elif abs(e.x - x2) < 8:
            self.drag_mode = "trim_r"
        elif x1 < e.x < x2:
            self.drag_mode = "move"
            self.offset = self.x2t(e.x) - self.clip["start"]
        else:
            self.drag_mode = "playhead"
            self.playhead = self.x2t(e.x)
            self.update_preview()

        self.draw()

    def drag(self, e):
        if not self.video or not self.drag_mode:
            return

        t = self.x2t(e.x)

        if self.drag_mode == "playhead":
            self.playhead = t
            self.update_preview()

        elif self.drag_mode == "move":
            dur = self.clip["end"] - self.clip["start"]
            new_start = max(0, min(t - self.offset, self.duration - dur))
            self.clip["start"] = new_start
            self.clip["end"] = min(self.clip["start"] + dur, self.duration)

        elif self.drag_mode == "trim_l" and t < self.clip["end"] - 0.2:
            self.clip["start"] = t

        elif self.drag_mode == "trim_r" and t > self.clip["start"] + 0.2:
            self.clip["end"] = t

        self.draw()

    def release(self, e):
        self.drag_mode = None

    # ===== PREVIEW =====
    def update_preview(self):
        """Update preview frame dari current playhead"""
        if not self.video:
            return

        # Update time display
        self.time_display.configure(
            text=f"{self.sec_to_time(self.playhead)} / {self.sec_to_time(self.duration)}"
        )

        try:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                out = f.name

            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-ss", str(self.playhead),
                    "-i", self.video,
                    "-frames:v", "1",
                    "-q:v", "2",
                    out
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5
            )

            img = Image.open(out).resize((PREVIEW_WIDTH, PREVIEW_HEIGHT), Image.Resampling.LANCZOS)
            self.tk_img = ImageTk.PhotoImage(img)
            self.preview.configure(image=self.tk_img, text="")
            os.remove(out)

        except Exception as e:
            self.preview.configure(text=f"ÔØî Error: {str(e)}")

    # ===== MPV PLAYBACK =====
    def play_preview_mpv(self):
        """Play preview dengan MPV dari start sampai end clip"""
        if not self.video or not self.clip:
            messagebox.showwarning("Warning", "Pilih video terlebih dahulu!")
            return

        try:
            start = self.clip["start"]
            end = self.clip["end"]

            # Build MPV command dengan trim
            cmd = [
                "mpv",
                f"--start={start}",
                f"--end={end}",
                "--no-audio-display",
                self.video
            ]

            # Run MPV di background
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        except FileNotFoundError:
            messagebox.showerror(
                "Error",
                "MPV tidak terinstall!\n\n"
                "Install MPV dari: https://mpv.io/installation/\n"
                "atau pakai: choco install mpv (Windows dengan Chocolatey)"
            )
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membuka MPV: {str(e)}")

    # ===== EXPORT =====
    def export_video(self):
        if not self.video or not self.clip:
            messagebox.showwarning("Warning", "Pilih video terlebih dahulu!")
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".mp4",
            filetypes=[("MP4 Video", "*.mp4"), ("All Files", "*.*")]
        )

        if not save_path:
            return

        try:
            start = self.clip["start"]
            duration = self.clip["end"] - self.clip["start"]

            cmd = [
                "ffmpeg", "-y",
                "-ss", str(start),
                "-i", self.video,
                "-t", str(duration),
                "-c", "copy",
                save_path
            ]

            messagebox.showinfo("Info", "Proses export dimulai...\nTunggu hingga selesai!")

            subprocess.run(cmd, check=True)

            messagebox.showinfo("Success", f"Video berhasil diekspor ke:\n{save_path}")

        except subprocess.CalledProcessError:
            messagebox.showerror("Error", "Gagal mengekspor video!")
        except Exception as e:
            messagebox.showerror("Error", f"Error: {str(e)}")

if __name__ == "__main__":
    app = VideoEditor()
    app.mainloop()
