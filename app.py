import streamlit as st
import yt_dlp
import os
import re
import shutil
import glob

# --- Check for FFmpeg ---
FFMPEG_AVAILABLE = shutil.which('ffmpeg') is not None

# --- i18n Translations ---
translations = {
    "en": {
        "app_title": "YouTube Video Downloader", "language": "Language", "url_placeholder": "Paste a YouTube video URL here",
        "search_button": "Search", "fetching_details": "Fetching video details...", "start_new_download": "Start New Download",
        "choose_video_format": "Choose a format:", "download_button": "Download", "downloading": "Downloading...",
        "processing": "Processing...", "download_ready": "Your download is ready:", "click_to_download": "Click to Download",
        "download_failed": "Download failed. The file was not found on disk.", "download_error": "An error occurred during download",
        "file_not_found_error": "The downloaded file could not be found.", "fetching_error": "Error fetching video info. Please ensure it's a valid YouTube URL.",
        "ffmpeg_warning_title": "FFmpeg Not Found", "ffmpeg_warning_body": "FFmpeg is required for merging streams and MP3 conversion.",
        "ffmpeg_install_link": "Please install it from [ffmpeg.org](https://ffmpeg.org/download.html).", "download_mode": "Download Mode",
        "simple_mode": "Simple", "advanced_mode": "Advanced (Combine)", "video_stream": "Video Stream", "audio_stream": "Audio Stream",
        "best_video_audio": "Best Quality (Video+Audio)", "best_audio_mp3": "Best Audio (MP3)", "unsupported_url": "This application only supports YouTube videos.",
        "download_starting": "Starting download...", "download_in_progress": "Downloading", "merging_streams": "Merging video and audio streams...",
        "converting_audio": "Converting to MP3...", "finalizing": "Finalizing download...", "complete": "Download Complete!"
    },
    "ar": {
        "app_title": "تنزيل فيديوهات اليوتيوب", "language": "اللغة", "url_placeholder": "الصق رابط فيديو يوتيوب هنا",
        "search_button": "بحث", "fetching_details": "جاري جلب تفاصيل الفيديو...", "start_new_download": "بدء تنزيل جديد",
        "choose_video_format": "اختر الصيغة:", "download_button": "تنزيل", "downloading": "جاري التنزيل...",
        "processing": "جاري المعالجة...", "download_ready": "التنزيل جاهز:", "click_to_download": "اضغط للتنزيل",
        "download_failed": "فشل التنزيل. لم يتم العثور على الملف.", "download_error": "حدث خطأ أثناء التنزيل",
        "file_not_found_error": "تعذر العثور على الملف الذي تم تنزيله.", "fetching_error": "خطأ في جلب معلومات الفيديو. يرجى التأكد من أنه رابط يوتيوب صالح.",
        "ffmpeg_warning_title": "FFmpeg غير موجود", "ffmpeg_warning_body": "FFmpeg مطلوب لدمج التدفقات وتحويل MP3.",
        "ffmpeg_install_link": "يرجى تثبيته من [ffmpeg.org](https://ffmpeg.org/download.html).", "download_mode": "وضع التنزيل",
        "simple_mode": "بسيط", "advanced_mode": "متقدم (دمج)", "video_stream": "بث الفيديو", "audio_stream": "بث الصوت",
        "best_video_audio": "أفضل جودة (فيديو + صوت)", "best_audio_mp3": "أفضل صوت (MP3)", "unsupported_url": "هذا التطبيق يدعم فيديوهات اليوتيوب فقط.",
        "download_starting": "جاري بدء التنزيل...", "download_in_progress": "جاري التنزيل", "merging_streams": "جاري دمج تدفقات الفيديو والصوت...",
        "converting_audio": "جاري التحويل إلى MP3...", "finalizing": "جاري إنهاء التنزيل...", "complete": "اكتمل التنزيل!"
    },
    "ru": {
        "app_title": "Загрузчик видео с YouTube", "language": "Язык", "url_placeholder": "Вставьте сюда URL-адрес видео с YouTube",
        "search_button": "Поиск", "fetching_details": "Получение сведений о видео...", "start_new_download": "Начать новую загрузку",
        "choose_video_format": "Выберите формат:", "download_button": "Скачать", "downloading": "Загрузка...",
        "processing": "Обработка...", "download_ready": "Ваша загрузка готова:", "click_to_download": "Нажмите, чтобы скачать",
        "download_failed": "Не удалось загрузить. Файл не найден на диске.", "download_error": "Произошла ошибка во время загрузки",
        "file_not_found_error": "Не удалось найти загруженный файл.", "fetching_error": "Ошибка при получении информации о видео. Убедитесь, что это действительный URL-адрес YouTube.",
        "ffmpeg_warning_title": "FFmpeg не найден", "ffmpeg_warning_body": "FFmpeg требуется для объединения потоков и преобразования в MP3.",
        "ffmpeg_install_link": "Пожалуйста, установите его с [ffmpeg.org](https://ffmpeg.org/download.html).", "download_mode": "Режим загрузки",
        "simple_mode": "Простой", "advanced_mode": "Расширенный (Объединить)", "video_stream": "Видеопоток", "audio_stream": "Аудиопоток",
        "best_video_audio": "Лучшее качество (Видео+Аудио)", "best_audio_mp3": "Лучшее аудио (MP3)", "unsupported_url": "Это приложение поддерживает только видео с YouTube.",
        "download_starting": "Начало загрузки...", "download_in_progress": "Загрузка выполняется", "merging_streams": "Объединение видео и аудиопотоков...",
        "converting_audio": "Преобразование в MP3...", "finalizing": "Завершение загрузки...", "complete": "Загрузка завершена!"
    }
}

# --- Helper Functions ---
def t(key):
    lang = st.session_state.get('lang', 'en')
    return translations.get(lang, translations["en"]).get(key, key)

def format_filesize(size_bytes):
    if not size_bytes: return "N/A"
    return f"{size_bytes / (1024*1024):.2f} MB"

def sanitize_filename(filename):
    return re.sub(r'[\\/*?:"<>|]', "_", filename)

def get_base_ydl_opts():
    """Return base yt-dlp options with anti-403 configuration"""
    return {
        'noplaylist': True,
        'quiet': False,
        'no_warnings': False,
        # Anti-403 measures
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'referer': 'https://www.youtube.com/',
        'http_headers': {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-us,en;q=0.5',
            'Sec-Fetch-Mode': 'navigate',
        },
        # Use IPv4 only (sometimes helps with 403)
        'source_address': '0.0.0.0',
    }

def get_video_info(url):
    try:
        opts = get_base_ydl_opts()
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        st.error(f"{t('fetching_error')} Error: {str(e)}")
        return None

def reset_state():
    if 'download_path' in st.session_state and st.session_state.download_path and os.path.exists(st.session_state.download_path):
        try: os.remove(st.session_state.download_path)
        except OSError: pass
    lang = st.session_state.get('lang', 'en')
    st.session_state.clear()
    st.session_state.lang = lang
    st.rerun()

def get_download_options(formats):
    video_streams, audio_streams = [], []
    if not formats: return [], []
    for f in formats:
        size = f.get('filesize') or f.get('filesize_approx')
        display = f"{f.get('resolution', f.get('format_note'))} ({f.get('ext')}) - {format_filesize(size)}"
        if f.get('vcodec', 'none') != 'none' and f.get('acodec', 'none') == 'none':
            video_streams.append({'display': display, 'id': f['format_id'], 'size': size or 0})
        elif f.get('acodec', 'none') != 'none' and f.get('vcodec', 'none') == 'none':
            audio_streams.append({'display': display, 'id': f['format_id'], 'size': size or 0})
    return sorted(video_streams, key=lambda x: x['size'], reverse=True), sorted(audio_streams, key=lambda x: x['size'], reverse=True)

def find_downloaded_file(base_path):
    """Search for the downloaded file with various extensions"""
    # Try exact match first
    for ext in ['mp4', 'mp3', 'mkv', 'webm', 'm4a', 'opus']:
        full_path = f"{base_path}.{ext}"
        if os.path.exists(full_path):
            return full_path

    # Try glob pattern match
    pattern = f"{base_path}.*"
    matches = glob.glob(pattern)
    if matches:
        return max(matches, key=os.path.getmtime)

    if os.path.exists(base_path):
        return base_path

    return None

def download_with_progress(info, format_str, output_tmpl):
    """Download with progress bar - returns file path"""

    num_files = 2 if '+' in format_str else 1
    completed_files = 0

    # Create containers for progress display
    progress_container = st.container()

    with progress_container:
        st.markdown("---")
        status_text = st.empty()
        progress_bar = st.progress(0.0)
        details_text = st.empty()
        st.markdown("---")

    def progress_hook(d):
        nonlocal completed_files

        try:
            if d['status'] == 'downloading':
                p_str = d.get('_percent_str', '0.0%').strip().replace('%', '')
                try:
                    file_progress = float(p_str) / 100.0
                    total_progress = (completed_files + file_progress) / num_files

                    progress_value = max(0.0, min(1.0, total_progress))
                    progress_bar.progress(progress_value)

                    percentage = int(progress_value * 100)
                    status_text.markdown(f"### 📥 {t('download_in_progress')}: **{percentage}%**")

                    speed = d.get('_speed_str', 'N/A')
                    eta = d.get('_eta_str', 'N/A')
                    downloaded = d.get('_downloaded_bytes_str', 'N/A')
                    total = d.get('_total_bytes_str', 'N/A')
                    details_text.info(f"⚡ Speed: {speed} | ⏱️ ETA: {eta} | 📊 Downloaded: {downloaded}/{total}")

                except (ValueError, TypeError, ZeroDivisionError):
                    pass

            elif d['status'] == 'finished':
                completed_files += 1
                total_progress = completed_files / num_files
                progress_bar.progress(total_progress)
                status_text.markdown(f"### ✅ File {completed_files}/{num_files} downloaded")

            elif d['status'] == 'processing':
                progress_bar.progress(1.0)
                postprocessor = str(d.get('postprocessor', ''))
                if 'FFmpegVideoRemuxer' in postprocessor or 'Merger' in postprocessor:
                    status_text.markdown(f"### ⚙️ {t('merging_streams')}")
                elif 'FFmpegExtractAudio' in postprocessor:
                    status_text.markdown(f"### 🎵 {t('converting_audio')}")
                else:
                    status_text.markdown(f"### ⚙️ {t('processing')}")
                details_text.info("Please wait...")

        except Exception:
            pass

    # Configure yt-dlp options with anti-403 measures
    ydl_opts = get_base_ydl_opts()
    ydl_opts.update({
        'progress_hooks': [progress_hook],
        'format': format_str,
        'outtmpl': f'{output_tmpl}.%(ext)s',
        'merge_output_format': 'mp4',
    })

    # Handle audio-only downloads
    if 'bestaudio' in format_str and '+' not in format_str:
        ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}]

    try:
        status_text.markdown(f"### 🚀 {t('download_starting')}")
        progress_bar.progress(0.0)

        # Download the video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([info['webpage_url']])

        # Find the downloaded file
        final_file = find_downloaded_file(output_tmpl)

        if final_file and os.path.exists(final_file):
            progress_bar.progress(1.0)
            status_text.markdown(f"### ✅ {t('complete')}")
            details_text.success(f"File saved: {os.path.basename(final_file)}")
            return final_file
        else:
            status_text.error(f"❌ {t('file_not_found_error')}")
            all_files = glob.glob(f"{output_tmpl}*")
            if all_files:
                details_text.warning(f"Found files: {', '.join([os.path.basename(f) for f in all_files])}")
            return None

    except Exception as e:
        status_text.error(f"❌ {t('download_error')}: {str(e)}")
        details_text.error("If you see 403 Forbidden error, YouTube may be blocking automated downloads. Try again in a few minutes.")
        return None

# --- Main App UI ---
st.set_page_config(layout="centered")

# Custom CSS for blue progress bar
st.markdown("""
<style>
    .stProgress > div > div > div > div {
        background-color: #1E90FF !important;
    }

    .stProgress > div > div > div {
        background-color: #E8E8E8 !important;
        height: 30px !important;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
for key in ['lang', 'video_info', 'download_path']:
    if key not in st.session_state:
        st.session_state[key] = None if key != 'lang' else 'en'

# Language Selection
lang_options = {"English": "en", "العربية": "ar", "Русский": "ru"}
selected_lang_key = st.radio("Language / اللغة / Язык", lang_options.keys(), horizontal=True)
st.session_state.lang = lang_options[selected_lang_key]

st.title(t("app_title"))

# STATE 1: DOWNLOAD COMPLETE
if st.session_state.download_path and os.path.exists(st.session_state.download_path):
    st.success("🎉 " + t("download_ready"))
    with open(st.session_state.download_path, "rb") as fp:
        st.download_button(
            label="📥 " + t("click_to_download"),
            data=fp,
            file_name=os.path.basename(st.session_state.download_path),
            key="download_complete_button",
            use_container_width=True
        )
    if st.button("🔄 " + t("start_new_download"), key="new_download_after_complete", use_container_width=True):
        reset_state()

# STATE 2: VIDEO INFO FETCHED
elif st.session_state.video_info:
    info = st.session_state.video_info
    video_streams, audio_streams = get_download_options(info.get('formats', []))

    st.header(info.get('title', 'video'))
    st.image(info.get('thumbnail', ''), use_container_width=True)

    mode = st.radio(t("download_mode"), [t('simple_mode'), t('advanced_mode')], horizontal=True, disabled=not FFMPEG_AVAILABLE)

    if not FFMPEG_AVAILABLE:
        st.warning(f"**{t('ffmpeg_warning_title')}**: {t('ffmpeg_warning_body')} {t('ffmpeg_install_link')}")

    format_str = None

    if mode == t('simple_mode'):
        simple_options = {
            t('best_video_audio'): 'best_video_audio',
            t('best_audio_mp3'): 'bestaudio/best'
        }
        selected_option_key = st.selectbox(t('choose_video_format'), list(simple_options.keys()))
        selected_option_value = simple_options[selected_option_key]

        if selected_option_value == 'best_video_audio':
            if video_streams and audio_streams:
                best_vid_id = video_streams[0]['id']
                best_aud_id = audio_streams[0]['id']
                format_str = f"{best_vid_id}+{best_aud_id}"
            else:
                format_str = 'bestvideo+bestaudio/best'
        else:
            format_str = selected_option_value

    else:  # Advanced mode
        if video_streams and audio_streams:
            vid_disp = st.selectbox(t('video_stream'), [v['display'] for v in video_streams])
            aud_disp = st.selectbox(t('audio_stream'), [a['display'] for a in audio_streams])
            vid_id = next((v['id'] for v in video_streams if v['display'] == vid_disp), None)
            aud_id = next((a['id'] for a in audio_streams if a['display'] == aud_disp), None)
            if vid_id and aud_id:
                format_str = f"{vid_id}+{aud_id}"
        else:
            st.warning("No separate streams found for advanced mode.")

    # Download button
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("⬇️ " + t("download_button"), disabled=not format_str, use_container_width=True):
            final_path = download_with_progress(info, format_str, sanitize_filename(info['title']))

            if final_path:
                st.session_state.download_path = final_path
                st.rerun()

    with col2:
        if st.button("🔄 " + t("start_new_download"), use_container_width=True):
            reset_state()

# STATE 3: INITIAL URL INPUT
else:
    url = st.text_input(t("url_placeholder"), key="url_input")
    if st.button("🔍 " + t("search_button"), use_container_width=True):
        if url and ('youtube.com' in url or 'youtu.be' in url):
            with st.spinner(t("fetching_details")):
                st.session_state.video_info = get_video_info(url)
                st.rerun()
        elif url:
            st.error(t("unsupported_url"))
