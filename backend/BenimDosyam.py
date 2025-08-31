#!/usr/bin/env python3
"""
BenimDosyam.py - Rastgele Post Verisi Simülasyonu

Bu dosya, Global Post & Sentiment Analysis platformu için rastgele post verisi üretir.
Gerçek veriler ile değiştirmek için bu dosyayı düzenleyebilirsiniz.

Kullanım:
    python BenimDosyam.py
"""

import asyncio
import websockets
import json
import random
import aiohttp
from datetime import datetime, timezone
from typing import List, Dict
import time

# API Konfigürasyonu
API_BASE_URL = "http://localhost:8001/api"
WS_URL = "ws://localhost:8001/ws"

# Rastgele veri havuzları
SAMPLE_USERNAMES = [
    "tech_enthusiast", "global_news", "sports_fan", "food_lover", "travel_blogger",
    "music_lover", "art_creator", "book_reader", "fitness_guru", "nature_lover",
    "gamer_pro", "fashion_style", "movie_buff", "science_nerd", "business_mind",
    "health_tips", "education_hub", "photography", "cooking_chef", "car_enthusiast",
    "crypto_trader", "startup_life", "social_impact", "innovation_lab", "future_tech",
    "climate_action", "youth_voice", "cultural_bridge", "local_news", "breaking_updates"
]

SAMPLE_POST_TEMPLATES = [
    # Teknoloji
    "🚀 Yapay zeka teknolojisinde yeni gelişmeler hayatımızı değiştirecek! #technology",
    "💡 Blockchain teknolojisi ile geleceği inşa ediyoruz #innovation",
    "🔥 Yeni startup projemiz için heyecanlıyız! #business",
    "📱 Mobile teknolojisinde devrim niteliğinde yenilikler geliyor #tech",
    
    # Spor
    "⚽ Bugünkü maç harikaydı! Takımımız muhteşem oynadı #sports",
    "🏀 Basketbol turnuvası için hazırlıklar devam ediyor #basketball",
    "🏃‍♂️ Maraton antrenmanları başladı, hedef 42km! #running",
    "🎾 Tenis kortlarında harika bir gün geçirdik #tennis",
    
    # Eğlence ve Kültür
    "🎬 Bu hafta vizyona giren film muhteşem! Herkese tavsiye ederim #entertainment",
    "🎵 Yeni çıkan albüm playlist'ime eklendi, sürekli dinliyorum #music",
    "📚 Okuduğum kitap gerçekten öğretici, herkese tavsiye ederim #education",
    "🎨 Sanat galerisinde geçirdiğim zaman çok ilhamlı geçti #art",
    
    # Yiyecek ve Seyahat
    "🍕 Bu şehrin en iyi pizzası burada! Lezzet mükemmel #food",
    "✈️ Seyahat planları yapıyorum, yeni yerler keşfetmek için sabırsızlanıyorum #travel",
    "🏖️ Tatil zamanı! Deniz, kum ve güneş tam da ihtiyacım olan şey #vacation",
    "🍜 Yerel mutfağı keşfetmek her zaman heyecan verici #cuisine",
    
    # İş ve Girişimcilik
    "💼 Yeni iş projemiz için ekip kuruyoruz, heyecan verici dönemler başlıyor #business",
    "📈 Piyasadaki son gelişmeler umut verici görünüyor #economics",
    "🤝 Networking etkinliği harika geçti, yeni bağlantılar kurduk #networking",
    "💰 Yatırım stratejilerimizi gözden geçiriyoruz #investment",
    
    # Sosyal Konular
    "🌍 Çevre koruma konusunda hepimizin sorumluluğu var #environment",
    "❤️ Toplumsal yardım projelerine katılmak çok anlamlı #socialimpact",
    "🎓 Eğitim herkesin hakkı, bu konuda daha çok çalışmalıyız #education",
    "🤲 Yardımlaşma ve dayanışma günümüzde çok önemli #solidarity",
    
    # Teknoloji ve Yenilik
    "🔬 Bilimsel araştırmalardaki ilerlemeler umut verici #science",
    "🤖 Otomasyon teknolojileri iş dünyasını değiştiriyor #automation",
    "🌐 İnternet çağında bilgi paylaşımı hiç bu kadar kolay olmamıştı #digital",
    "⚡ Yenilenebilir enerji kaynaklarına geçiş hızlanıyor #renewable",
    
    # Kişisel Gelişim
    "💪 Fitness yolculuğumda yeni hedefler belirliyorum #fitness",
    "🧠 Sürekli öğrenme alışkanlığı geliştirmek çok önemli #learning",
    "😌 Mindfulness pratiği günlük rutinimin bir parçası oldu #wellness",
    "🎯 Hedeflere odaklanmak başarının anahtarı #motivation"
]

class PostSimulator:
    def __init__(self):
        self.countries = []
        self.hashtags = []
        self.keywords = []
        self.running = False
        
    async def load_initial_data(self):
        """API'den ülke, hashtag ve anahtar kelime verilerini yükle"""
        try:
            async with aiohttp.ClientSession() as session:
                # Initialize sample data
                await session.post(f"{API_BASE_URL}/initialize-data")
                
                # Load countries
                async with session.get(f"{API_BASE_URL}/countries") as response:
                    self.countries = await response.json()
                
                # Load hashtags
                async with session.get(f"{API_BASE_URL}/hashtags") as response:
                    self.hashtags = await response.json()
                
                # Load keywords
                async with session.get(f"{API_BASE_URL}/keywords") as response:
                    self.keywords = await response.json()
                    
                print(f"✅ Veri yüklendi: {len(self.countries)} ülke, {len(self.hashtags)} hashtag, {len(self.keywords)} anahtar kelime")
                
        except Exception as e:
            print(f"❌ Veri yükleme hatası: {e}")
            # Fallback sample data
            self.countries = [
                {"id": "1", "country_name": "Turkey", "country_code": "TR", "latitude": 38.9637, "longitude": 35.2433},
                {"id": "2", "country_name": "United States", "country_code": "US", "latitude": 39.8283, "longitude": -98.5795},
                {"id": "3", "country_name": "Germany", "country_code": "DE", "latitude": 51.1657, "longitude": 10.4515}
            ]
            self.hashtags = [
                {"id": "1", "hashtag": "#technology", "country_id": "1"},
                {"id": "2", "hashtag": "#news", "country_id": "2"},
                {"id": "3", "hashtag": "#business", "country_id": "3"}
            ]
    
    def generate_random_post(self) -> Dict:
        """Rastgele post verisi oluştur"""
        username = random.choice(SAMPLE_USERNAMES)
        post_content = random.choice(SAMPLE_POST_TEMPLATES)
        source_country = random.choice(self.countries)
        
        # %60 olasılıkla hedef ülke ekle (uluslararası post simülasyonu)
        target_country = None
        if random.random() < 0.6:
            # Kaynak ülkeden farklı bir hedef ülke seç
            other_countries = [c for c in self.countries if c["id"] != source_country["id"]]
            if other_countries:
                target_country = random.choice(other_countries)
        
        # Country'ye ait hashtag'ları bul, yoksa rastgele seç
        country_hashtags = [h for h in self.hashtags if h["country_id"] == source_country["id"]]
        if not country_hashtags:
            country_hashtags = self.hashtags
        
        hashtag = random.choice(country_hashtags) if country_hashtags else {"id": "1", "hashtag": "#general"}
        
        # Hedef ülke varsa post içeriğini güncelle
        if target_country:
            post_content = f"{post_content} 🌍 Greetings to {target_country['country_name']}!"
        
        # Rastgele sentiment ekle (gerçek uygulamada sentiment analizi yapılacak)
        sentiments = ["Positive", "Negative", "Neutral"]
        sentiment = random.choice(sentiments)
        
        post_data = {
            "hashtag_id": hashtag["id"],
            "country_id": source_country["id"],
            "username": username,
            "post_content": post_content,
            "user_image_url": f"https://api.dicebear.com/7.x/avataaars/svg?seed={username}",
            "post_url": f"https://example.com/posts/{random.randint(100000, 999999)}",
            "sentiment": sentiment
        }
        
        # Hedef ülke varsa ekle
        if target_country:
            post_data["target_country_id"] = target_country["id"]
        
        return post_data
    
    async def send_post_to_api(self, post_data: Dict):
        """Post verisini API'ye gönder"""
        try:
            async with aiohttp.ClientSession() as session:
                # Remove sentiment from post data (it's not part of the API model)
                api_post_data = {k: v for k, v in post_data.items() if k != "sentiment"}
                
                async with session.post(f"{API_BASE_URL}/posts", json=api_post_data) as response:
                    if response.status == 200:
                        result = await response.json()
                        print(f"📤 Post gönderildi: @{post_data['username']} - {post_data['country_id']}")
                        
                        # Add sentiment analysis if available
                        if "sentiment" in post_data:
                            sentiment_data = {
                                "post_id": result["id"],
                                "result": post_data["sentiment"]
                            }
                            async with session.post(f"{API_BASE_URL}/sentiment-analysis", json=sentiment_data) as sentiment_response:
                                if sentiment_response.status == 200:
                                    print(f"📊 Sentiment analizi eklendi: {post_data['sentiment']}")
                        
                        return result
                    else:
                        print(f"❌ API hatası: {response.status}")
                        return None
        except Exception as e:
            print(f"❌ Post gönderme hatası: {e}")
            return None
    
    async def run_simulation(self, posts_per_minute: int = 10, duration_minutes: int = 60):
        """Post simülasyonunu çalıştır"""
        print(f"🚀 Simülasyon başlatılıyor: {posts_per_minute} post/dakika, {duration_minutes} dakika süre")
        
        await self.load_initial_data()
        
        if not self.countries or not self.hashtags:
            print("❌ Gerekli veriler yüklenemedi, simülasyon durduruluyor")
            return
        
        self.running = True
        interval = 60 / posts_per_minute  # Saniye cinsinden interval
        end_time = time.time() + (duration_minutes * 60)
        
        post_count = 0
        try:
            while self.running and time.time() < end_time:
                # Rastgele post oluştur ve gönder
                post_data = self.generate_random_post()
                result = await self.send_post_to_api(post_data)
                
                if result:
                    post_count += 1
                    
                    # Progress göstergesi
                    remaining_time = max(0, end_time - time.time())
                    print(f"📈 İlerleme: {post_count} post gönderildi, {remaining_time/60:.1f} dakika kaldı")
                
                # Interval kadar bekle
                await asyncio.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n⏹️ Simülasyon kullanıcı tarafından durduruldu")
        
        self.running = False
        print(f"✅ Simülasyon tamamlandı: Toplam {post_count} post gönderildi")
    
    def stop_simulation(self):
        """Simülasyonu durdur"""
        self.running = False
        print("🛑 Simülasyon durdurma komutu verildi")

async def main():
    """Ana fonksiyon - simülasyonu başlat"""
    simulator = PostSimulator()
    
    print("🌍 Global Post & Sentiment Analysis - Veri Simülatörü")
    print("=" * 60)
    print("Bu araç rastgele post verisi üretir ve API'ye gönderir.")
    print("Gerçek veriler için bu dosyayı düzenleyebilirsiniz.")
    print("=" * 60)
    
    try:
        # Parametreleri buradan ayarlayabilirsiniz
        POSTS_PER_MINUTE = 15  # Dakikada kaç post üretilecek
        DURATION_MINUTES = 30  # Simülasyon süresi (dakika)
        
        print(f"⚙️ Parametreler: {POSTS_PER_MINUTE} post/dakika, {DURATION_MINUTES} dakika")
        print("🔧 Bu parametreleri değiştirmek için BenimDosyam.py dosyasını düzenleyin")
        print()
        
        await simulator.run_simulation(POSTS_PER_MINUTE, DURATION_MINUTES)
        
    except Exception as e:
        print(f"❌ Beklenmeyen hata: {e}")
    
    print("👋 Simülatör kapatılıyor...")

if __name__ == "__main__":
    asyncio.run(main())