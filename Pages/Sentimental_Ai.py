import cv2
import subprocess
import whisper
import os
import streamlit as st
import time
from collections import Counter

# Try to import utils, if not found, use inline functions
try:
    from Pages.utils import set_png_as_page_bg, apply_css_styles, user_authentication
except ImportError:
    st.error("❌ utils.py file not found. Please create utils.py in the same directory.")
    st.info("📁 Expected location: C:\\Users\\Ajay Kumar\\Desktop\\SentimeantalAl\\Pages\\utils.py")
    st.stop()

# Try to import DeepFace with error handling
DEEPFACE_AVAILABLE = False
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except Exception as e:
    st.warning(f"⚠️ DeepFace not available: {e}")
    st.info("💡 To enable emotion detection, run: pip install tf-keras")

# Import transformers
try:
    from transformers import pipeline
except ImportError:
    st.error("❌ Transformers library not found. Please run: pip install transformers")
    st.stop()

# Set background
set_png_as_page_bg('background_img.jpg')

# Apply CSS styles
apply_css_styles()

# User authentication
user_authentication()

# Main content
st.write("<div style='margin-top: 60px;'></div>", unsafe_allow_html=True)
st.markdown('<p class="title">Emosentia</p>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Welcome, %s!</p>' % st.session_state.username, unsafe_allow_html=True)
st.markdown('<p class="subtitle">Real-time Emotion and Sentiment Detection in Video Speech</p>', unsafe_allow_html=True)

# Display feature status
if not DEEPFACE_AVAILABLE:
    st.info("ℹ️ Running in limited mode - Sentiment analysis only (no emotion detection)")

# Initialize sentiment analysis model with error handling
@st.cache_resource
def load_sentiment_analyzer():
    try:
        return pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
    except Exception as e:
        st.error(f"Error loading sentiment analyzer: {e}")
        return None

sentiment_analyzer = load_sentiment_analyzer()

# Video processing
if st.session_state.logged_in:
    video_file = st.file_uploader("📤 Upload a video file", type=["mp4", "mov", "avi"])
    
    if video_file is not None and sentiment_analyzer is not None:
        # Create temporary directory if it doesn't exist
        os.makedirs("temp", exist_ok=True)
        
        video_path = os.path.join("temp", "uploaded_video.mp4")
        reencoded_video_path = os.path.join("temp", "reencoded_video.mp4")
        converted_audio_path = os.path.join("temp", "converted_audio.wav")
        output_video_path = os.path.join("temp", "output_video.mp4")
        
        # Save uploaded video
        with open(video_path, 'wb') as f:
            f.write(video_file.read())

        with st.spinner("🔄 Processing video... This may take a few minutes."):
            # Step 1: Re-encode video to avoid codec issues
            st.info("Step 1/5: Re-encoding video...")
            try:
                result = subprocess.run([
                    'ffmpeg', '-y', '-i', video_path, 
                    '-c:v', 'libx264', '-preset', 'medium',
                    '-c:a', 'aac', '-strict', 'experimental', 
                    '-movflags', '+faststart',
                    reencoded_video_path
                ], check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                st.error("❌ Error re-encoding video. Make sure FFmpeg is installed.")
                st.error(f"Error details: {e.stderr if e.stderr else str(e)}")
                st.info("💡 Install FFmpeg from: https://ffmpeg.org/download.html")
                st.stop()
            except FileNotFoundError:
                st.error("❌ FFmpeg not found. Please install FFmpeg.")
                st.info("💡 Install FFmpeg from: https://ffmpeg.org/download.html")
                st.stop()

            # Step 2: Extract audio with overwrite flag
            st.info("Step 2/5: Extracting audio...")
            try:
                subprocess.run([
                    'ffmpeg', '-y', '-i', reencoded_video_path, 
                    '-acodec', 'pcm_s16le', '-ar', '16000',
                    '-ac', '1', converted_audio_path
                ], check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                st.error(f"❌ Error extracting audio: {e}")
                st.stop()

            # Step 3: Transcribe audio
            st.info("Step 3/5: Transcribing audio with Whisper...")
            try:
                model = whisper.load_model("base")
                result = model.transcribe(converted_audio_path, language="en", fp16=False)
                transcribed_text = result["text"]
                segments = result["segments"]
                
                if not segments:
                    st.warning("⚠️ No speech detected in the video.")
                    st.stop()
                    
            except Exception as e:
                st.error(f"❌ Error transcribing audio: {e}")
                st.stop()

            # Step 4: Analyze sentiment for each segment
            st.info("Step 4/5: Analyzing sentiment...")
            sentence_sentiments = []
            sentiment_counts = Counter()
            
            for segment in segments:
                start_time = segment['start']
                end_time = segment['end']
                sentence = segment['text'].strip()
                
                if sentence:  # Only analyze non-empty sentences
                    try:
                        # Limit text length for sentiment analysis
                        text_to_analyze = sentence[:512]
                        sentiment_result = sentiment_analyzer(text_to_analyze)[0]
                        sentiment_label = sentiment_result['label']
                        confidence = sentiment_result['score']
                        sentence_sentiments.append((sentence, sentiment_label, confidence, start_time, end_time))
                        sentiment_counts[sentiment_label] += 1
                    except Exception as e:
                        st.warning(f"⚠️ Error analyzing sentiment for segment: {e}")
                        sentence_sentiments.append((sentence, "UNKNOWN", 0.0, start_time, end_time))

            # Determine overall sentiment
            if sentiment_counts:
                overall_sentiment = sentiment_counts.most_common(1)[0][0]
            else:
                overall_sentiment = "UNKNOWN"

            # Step 5: Process video with captions and emotion detection
            st.info("Step 5/5: Adding captions" + (" and detecting emotions..." if DEEPFACE_AVAILABLE else "..."))
            
            cap = cv2.VideoCapture(reencoded_video_path)
            
            if not cap.isOpened():
                st.error("❌ Error opening video file")
                st.stop()
            
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

            # Prepare video output using cv2.VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))

            if not writer.isOpened():
                st.error("❌ Error creating output video file")
                cap.release()
                st.stop()

            frame_count = 0
            current_segment_index = 0

            font_scale = 0.6
            thickness = 2

            # Load OpenCV's face detector only if DeepFace is available
            face_cascade = None
            if DEEPFACE_AVAILABLE:
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                face_cascade.last_emotion = {}

            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Cache for detected faces
            cached_faces = []
            last_face_detection_frame = -10

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # Update progress
                if frame_count % 30 == 0:
                    progress = min(frame_count / total_frames, 1.0)
                    progress_bar.progress(progress)
                    status_text.text(f"Processing frame {frame_count}/{total_frames}")

                # Detect faces
                faces = []
                if DEEPFACE_AVAILABLE and face_cascade is not None:
                    if frame_count - last_face_detection_frame >= 10:
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        cached_faces = face_cascade.detectMultiScale(
                            gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50)
                        )
                        last_face_detection_frame = frame_count
                    faces = cached_faces

                # Display subtitles
                if current_segment_index < len(sentence_sentiments):
                    segment_text, segment_sentiment, confidence, start_time, end_time = sentence_sentiments[current_segment_index]
                    segment_frame_start = int(start_time * fps)
                    segment_frame_end = int(end_time * fps)

                    if segment_frame_start <= frame_count < segment_frame_end:
                        display_text = f"{segment_text} ({segment_sentiment})"
                        
                        # Split long text into multiple lines
                        max_width = width - 100
                        words = display_text.split()
                        lines = []
                        current_line = []
                        
                        for word in words:
                            test_line = ' '.join(current_line + [word])
                            text_size = cv2.getTextSize(test_line, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
                            if text_size[0] <= max_width:
                                current_line.append(word)
                            else:
                                if current_line:
                                    lines.append(' '.join(current_line))
                                current_line = [word]
                        
                        if current_line:
                            lines.append(' '.join(current_line))

                        # Draw text lines
                        y_offset = height - 100
                        for line in reversed(lines):
                            text_size = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
                            text_x = (width - text_size[0]) // 2
                            text_y = y_offset

                            # Draw semi-transparent background
                            overlay = frame.copy()
                            cv2.rectangle(overlay, 
                                        (text_x - 15, text_y - text_size[1] - 10),
                                        (text_x + text_size[0] + 15, text_y + 10),
                                        (0, 0, 0), -1)
                            cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

                            # Draw the text
                            cv2.putText(frame, line, (text_x, text_y), 
                                      cv2.FONT_HERSHEY_SIMPLEX,
                                      font_scale, (255, 255, 255), thickness, cv2.LINE_AA)
                            
                            y_offset -= text_size[1] + 15

                    elif frame_count >= segment_frame_end:
                        current_segment_index += 1

                # Process faces for emotion detection
                if DEEPFACE_AVAILABLE:
                    for (x, y, w, h) in faces:
                        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

                        emotion = None
                        if frame_count % 15 == 0:
                            face_roi = frame[y:y + h, x:x + w]
                            try:
                                emotion_analysis = DeepFace.analyze(
                                    face_roi, 
                                    actions=['emotion'], 
                                    enforce_detection=False,
                                    silent=True
                                )
                                
                                if isinstance(emotion_analysis, list):
                                    emotion = emotion_analysis[0]['dominant_emotion']
                                else:
                                    emotion = emotion_analysis['dominant_emotion']

                                face_cascade.last_emotion[(x, y)] = emotion
                            except:
                                emotion = face_cascade.last_emotion.get((x, y))
                        else:
                            emotion = face_cascade.last_emotion.get((x, y))

                        if emotion:
                            label = emotion.capitalize()
                            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                            
                            cv2.rectangle(frame, 
                                        (x, y - label_size[1] - 20),
                                        (x + label_size[0] + 10, y - 5),
                                        (0, 255, 0), -1)
                            
                            cv2.putText(frame, label, (x + 5, y - 10), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2, cv2.LINE_AA)

                writer.write(frame)
                frame_count += 1

            cap.release()
            writer.release()
            
            progress_bar.progress(1.0)
            status_text.text("✅ Video processing complete!")
            time.sleep(1)

            # Convert video for web
            st.info("🔄 Converting video for web playback...")
            final_output_path = os.path.join("temp", "final_output.mp4")
            try:
                subprocess.run([
                    'ffmpeg', '-y', '-i', output_video_path,
                    '-c:v', 'libx264', '-preset', 'fast',
                    '-crf', '22', '-c:a', 'aac', '-b:a', '128k',
                    '-movflags', '+faststart',
                    final_output_path
                ], check=True, capture_output=True, text=True)
            except:
                final_output_path = output_video_path

        # Display results
        st.success("✅ Processing complete!")
        st.markdown("### 🎬 Video with Captions" + (" and Emotion Detection" if DEEPFACE_AVAILABLE else ""))
        
        try:
            if os.path.exists(final_output_path):
                with open(final_output_path, "rb") as video_file:
                    video_bytes = video_file.read()
                    st.video(video_bytes)
        except Exception as e:
            st.error(f"❌ Error displaying video: {e}")

        # Display text analysis
        st.markdown("### 📝 Extracted Text and Sentiment Analysis")
        
        if sentence_sentiments:
            for idx, (sentence, sentiment, confidence, start_time, end_time) in enumerate(sentence_sentiments, start=1):
                with st.expander(f"Segment {idx} ({start_time:.1f}s - {end_time:.1f}s)"):
                    st.markdown(f"**Text:** {sentence}")
                    st.markdown(f"**Sentiment:** {sentiment} (Confidence: {confidence:.2%})")
        else:
            st.warning("No text segments found")

        # Sentiment summary
        st.markdown("### 📊 Sentiment Summary")
        
        if sentiment_counts:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Sentiment Distribution:**")
                for sentiment, count in sentiment_counts.items():
                    percentage = (count / sum(sentiment_counts.values())) * 100
                    st.markdown(f"- {sentiment.capitalize()}: {count} segments ({percentage:.1f}%)")
            
            with col2:
                st.markdown("**Overall Assessment:**")
                st.markdown(f"### {overall_sentiment.upper()}")
                
                emoji_map = {"POSITIVE": "😊", "NEGATIVE": "😞", "NEUTRAL": "😐"}
                if overall_sentiment in emoji_map:
                    st.markdown(f"# {emoji_map[overall_sentiment]}")
            
        # Cleanup button
        if st.button("🗑️ Clean up temporary files"):
            try:
                for file_path in [video_path, reencoded_video_path, converted_audio_path, output_video_path, final_output_path]:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                st.success("✅ Temporary files cleaned up!")
            except Exception as e:
                st.warning(f"⚠️ Could not clean up some files: {e}")

else:
    st.warning("⚠️ Please log in to upload a video.")