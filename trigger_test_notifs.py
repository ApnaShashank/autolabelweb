
import notifications_manager as nm

def test():
    print("Adding test notifications...")
    nm.add_notification("ERROR", "API Rate Limit", "Gemini API has reached its free tier quota. Rotating keys now.")
    nm.add_notification("WARNING", "Low Resolution", "5 images were skipped due to low resolution (< 512px).")
    nm.add_notification("INFO", "Sourcing Started", "Pipeline initiated for 'Retail E-commerce' domain.")
    print("Done. Open dashboard to see them.")

if __name__ == "__main__":
    test()
