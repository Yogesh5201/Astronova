import sys
import re

with open("apps/mobile/src/features/places/PlaceField.tsx", "r", encoding="utf-8") as f:
    content = f.read()

patch_code = """
  const [isSearchingOnline, setIsSearchingOnline] = useState(false);

  const searchOnline = async () => {
    if (!placeLabel) return;
    setIsSearchingOnline(true);
    try {
      const nomRes = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(placeLabel)}&format=json&limit=1`, {
        headers: { 'User-Agent': 'Astrova-App/1.0' }
      });
      const nomData = await nomRes.json();
      if (nomData && nomData.length > 0) {
        const place = nomData[0];
        const lat = parseFloat(place.lat);
        const lon = parseFloat(place.lon);
        
        const tzRes = await fetch(`https://timeapi.io/api/TimeZone/coordinate?latitude=${lat}&longitude=${lon}`);
        const tzData = await tzRes.json();
        
        onChange({
          placeLabel: place.display_name,
          latitude: lat.toString(),
          longitude: lon.toString(),
          ianaTimezone: tzData.timeZone || 'Asia/Kolkata'
        });
      } else {
        alert("City not found online.");
      }
    } catch (e) {
      alert("Error searching online.");
    } finally {
      setIsSearchingOnline(false);
    }
  };
"""

# Insert state
if "searchOnline" not in content:
    content = content.replace("const [showManual, setShowManual] = useState(false);", "const [showManual, setShowManual] = useState(false);\n" + patch_code)
    
    # Insert button
    btn_code = """
        <Button 
          title={isSearchingOnline ? "Searching..." : `Search online for '${placeLabel}'`}
          variant="secondary"
          onPress={searchOnline}
          disabled={isSearchingOnline}
          style={{ marginTop: 8 }}
        />
    """
    # Find where the map ends
    content = content.replace("</Card>\n      ) : null}", btn_code + "\n      </Card>\n      ) : null}")

with open("apps/mobile/src/features/places/PlaceField.tsx", "w", encoding="utf-8") as f:
    f.write(content)
