import sys

with open("apps/mobile/src/features/places/PlaceField.tsx", "r", encoding="utf-8") as f:
    content = f.read()

original_search = """
        const tzRes = await fetch(`https://timeapi.io/api/TimeZone/coordinate?latitude=${lat}&longitude=${lon}`);
        const tzData = await tzRes.json();
        
        onSelectPlace({
          id: 'online-' + Date.now(),
          name: place.name || q,
          admin: '',
          country: '',
          cc: '',
          lat,
          lng: lon,
          tz: tzData.timeZone || 'Asia/Kolkata',
          pop: 0,
          aliases: []
        });
"""

fast_path_search = """
        let tz = 'Asia/Kolkata';
        // Fast-path India to skip the slow TimeZone API
        if (!place.display_name.toLowerCase().includes('india')) {
          try {
            const tzRes = await fetch(`https://timeapi.io/api/TimeZone/coordinate?latitude=${lat}&longitude=${lon}`);
            const tzData = await tzRes.json();
            if (tzData.timeZone) tz = tzData.timeZone;
          } catch (e) {
            console.warn("Timezone API failed", e);
          }
        }
        
        onSelectPlace({
          id: 'online-' + Date.now(),
          name: place.name || q,
          admin: '',
          country: '',
          cc: '',
          lat,
          lng: lon,
          tz: tz,
          pop: 0,
          aliases: []
        });
"""

content = content.replace(original_search.strip('\n'), fast_path_search.strip('\n'))

with open("apps/mobile/src/features/places/PlaceField.tsx", "w", encoding="utf-8") as f:
    f.write(content)
