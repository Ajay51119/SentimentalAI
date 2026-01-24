import cv2
import subprocess
import whisper
from deepface import DeepFace
from transformers import pipeline
import os
import streamlit as st
import skvideo.io
import time
from collections import Counter
from utils import set_png_as_page_bg, apply_css_styles, user_authentication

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

# Sentiment analysis model
sentiment_analyzer = pipeline("sentiment-analysis")

# Video processing
if st.session_state.logged_in:
    video_file = st.file_uploader("Upload a file", type=["mp4", "mov", "avi"])
    if video_file is not None:
        video_path = "uploaded_video.mp4"
        with open(video_path, 'wb') as f:
            f.write(video_file.read())

        # Step 1: Re-encode video to avoid codec issues
        reencoded_video_path = "reencoded_video.mp4"
        subprocess.run([
            'ffmpeg', '-y', '-i', video_path, '-c:v', 'libx264', '-c:a', 'aac', '-strict', 'experimental', reencoded_video_path
        ])

        # Step 2: Extract audio with overwrite flag
        converted_audio_path = "converted_audio.wav"
        subprocess.run([
            'ffmpeg', '-y', '-i', reencoded_video_path, '-acodec', 'pcm_s16le', '-ar', '44100', converted_audio_path
        ])

        try:
            # Step 3: Transcribe audio
            model = whisper.load_model("base")
            result = model.transcribe(converted_audio_path, language="en")
            transcribed_text = result["text"]
            segments = result["segments"]
        except Exception as e:
            st.error(f"Error transcribing audio: {e}")

        # Step 4: Analyze sentiment for each segment
        sentence_sentiments = []
        sentiment_counts = Counter()
        for segment in segments:
            start_time = segment['start']
            end_time = segment['end']
            sentence = segment['text'].strip()
            sentiment_result = sentiment_analyzer(sentence)[0]
            sentiment_label = sentiment_result['label']
            sentence_sentiments.append((sentence, sentiment_label, start_time, end_time))
            sentiment_counts[sentiment_label] += 1

        # Determine overall sentiment
        overall_sentiment = sentiment_counts.most_common(1)[0][0]

        # Video captioning with emotions
        cap = cv2.VideoCapture(reencoded_video_path)
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)

        # Prepare video output
        writer = skvideo.io.FFmpegWriter("output_video.mp4", outputdict={'-r': str(fps)})

        frame_count = 0
        current_segment_index = 0

        font_scale = 0.3  # Smaller font size
        thickness = 1     # Thinner text

        # Load OpenCV's face detector
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Detect faces in the frame
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

            # Display the subtitle in the middle of the video
            if current_segment_index < len(sentence_sentiments):
                segment = sentence_sentiments[current_segment_index]
                segment_text, segment_sentiment, start_time, end_time = segment
                segment_frame_start = int(start_time * fps)
                segment_frame_end = int(end_time * fps)

                if segment_frame_start <= frame_count < segment_frame_end:
                    # Combine text with sentiment
                    display_text = f"{segment_text} ({segment_sentiment})"

                    # Calculate text size
                    text_size = cv2.getTextSize(display_text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)[0]
                    text_x = (width - text_size[0]) // 2  # Center horizontally
                    text_y = height - 50  # Adjust position to avoid corners

                    # Draw a semi-transparent rectangle behind the text
                    cv2.rectangle(frame, (text_x - 10, text_y - text_size[1] - 10),
                                  (text_x + text_size[0] + 10, text_y + 10),
                                  (0, 0, 0), -1)  # Black rectangle

                    # Draw the text
                    cv2.putText(frame, display_text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX,
                                font_scale, (255, 255, 255), thickness)

                elif frame_count >= segment_frame_end:
                    current_segment_index += 1

            # Loop through detected faces and apply emotion detection
            for (x, y, w, h) in faces:
                # Draw bounding box around face
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

                # Extract face ROI
                face_roi = frame[y:y + h, x:x + w]
                face_rgb = cv2.cvtColor(face_roi, cv2.COLOR_BGR2RGB)  # Convert to RGB for DeepFace

                try:
                    # Perform emotion detection on the face region
                    emotion_analysis = DeepFace.analyze(face_rgb, actions=['emotion'], enforce_detection=False)
                    emotion = emotion_analysis[0]['dominant_emotion']

                    # Display emotion on the bounding box
                    cv2.putText(frame, emotion, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 255, 0), thickness)
                except Exception as e:
                    st.warning(f"Could not detect emotion for some faces: {e}")

            # Write frame to output video
            writer.writeFrame(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            frame_count += 1

        cap.release()
        writer.close()
        time.sleep(2)  # Ensure file is written

        # Display the video with captions using Streamlit's built-in method
        st.markdown("### Video with Captions")
        try:
            with open("output_video.mp4", "rb") as video_file:
                video_bytes = video_file.read()
                st.video(video_bytes, format="video/mp4", start_time=0)
        except Exception as e:
            st.error(f"Error loading video: {e}")

        # Display extracted text and sentiment analysis below the video
        st.markdown("### Extracted Text and Sentiment Analysis")
        for idx, (sentence, sentiment, start_time, end_time) in enumerate(sentence_sentiments, start=1):
            st.markdown(f"**Segment {idx}:**")
            st.markdown(f"Text: {sentence}")
            st.markdown(f"Sentiment: {sentiment}")

        # Display sentiment distribution and overall sentiment
        st.markdown("### Sentiment Summary")
        for sentiment, count in sentiment_counts.items():
            st.markdown(f"{sentiment.capitalize()}: {count} segments")
        st.markdown(f"**Overall Sentiment: {overall_sentiment.upper()}**")
else:
    st.warning("Please log in to upload a video.")