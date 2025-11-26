from fer import FER
import cv2

def detect_emotion(image_path):
    # Load the image
    image = cv2.imread(image_path)
    
    # Initialize the FER detector
    detector = FER(mtcnn=True)
    
    # Detect emotions
    result = detector.detect_emotions(image)
    
    if result:
        # Get the most likely emotion
        top_emotion, score = detector.top_emotion(image)
        print(f"Detected emotion: {top_emotion} with confidence {score}")
    else:
        print("No face detected or unable to determine emotion.")

if __name__ == "__main__":
    # Path to the image file
    image_path = input("Enter the path to the image: ")
    detect_emotion(image_path)