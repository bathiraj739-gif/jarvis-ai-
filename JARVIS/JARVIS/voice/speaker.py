import pyttsx3

class Speaker:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 170)

    def speak(self, text):
        try:
            print("Speaking:", text.encode('ascii', errors='ignore').decode('ascii'))
        except:
            print("Speaking: [non-ascii text]")
        self.engine.say(text)
        self.engine.runAndWait()
