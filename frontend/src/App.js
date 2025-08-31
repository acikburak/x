import React, { useEffect, useState, useRef } from "react";
import "./App.css";
import axios from "axios";
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card";
import { Button } from "./components/ui/button";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { ScrollArea } from "./components/ui/scroll-area";
import { Separator } from "./components/ui/separator";
import { Switch } from "./components/ui/switch";
import { Label } from "./components/ui/label";
import { Globe, MapPin, TrendingUp, Users, Hash, MessageSquare, BarChart3, Activity } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const WS_URL = BACKEND_URL.replace('https://', 'wss://').replace('http://', 'ws://');

function App() {
  const [posts, setPosts] = useState([]);
  const [countries, setCountries] = useState([]);  
  const [hashtags, setHashtags] = useState([]);
  const [sentimentAnalysis, setSentimentAnalysis] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [showPositive, setShowPositive] = useState(true);
  const [showNegative, setShowNegative] = useState(true);
  const [showNeutral, setShowNeutral] = useState(true);
  const [realtimeEnabled, setRealtimeEnabled] = useState(true);
  
  // Timeline controls
  const [timelineMode, setTimelineMode] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);
  const [currentTime, setCurrentTime] = useState(0);
  const [maxTime, setMaxTime] = useState(0);
  const [timelinePosts, setTimelinePosts] = useState([]);
  
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const wsRef = useRef(null);
  const markersRef = useRef({});
  const flyingBirdsRef = useRef({});
  const speechBubblesRef = useRef({});
  const timelineIntervalRef = useRef(null);

  // Initialize map
  useEffect(() => {
    if (mapRef.current && !mapInstance.current) {
      mapInstance.current = L.map(mapRef.current, {
        center: [20, 0],
        zoom: 2,
        zoomControl: true,
        scrollWheelZoom: true
      });

      // Dark cyber theme map - CartoDB Dark Matter (free)
      L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '© OpenStreetMap © CartoDB',
        maxZoom: 20,
        subdomains: ['a', 'b', 'c', 'd']
      }).addTo(mapInstance.current);

      // Fix default marker icons
      delete L.Icon.Default.prototype._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
        iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
      });
    }

    return () => {
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
      }
    };
  }, []);

  // WebSocket connection
  useEffect(() => {
    if (realtimeEnabled) {
      connectWebSocket();
    } else {
      disconnectWebSocket();
    }

    return () => {
      disconnectWebSocket();
    };
  }, [realtimeEnabled]);

  const connectWebSocket = () => {
    try {
      wsRef.current = new WebSocket(`${WS_URL}/ws`);
      
      wsRef.current.onopen = () => {
        setIsConnected(true);
        console.log('WebSocket connected');
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'new_post') {
            handleNewPost(data);
          }
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      wsRef.current.onclose = () => {
        setIsConnected(false);
        console.log('WebSocket disconnected');
        // Reconnect after 3 seconds
        setTimeout(() => {
          if (realtimeEnabled) {
            connectWebSocket();
          }
        }, 3000);
      };

      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (error) {
      console.error('Error connecting to WebSocket:', error);
    }
  };

  const disconnectWebSocket = () => {
    if (wsRef.current) {
      wsRef.current.close();
  // Timeline playback effect
  useEffect(() => {
    if (timelineMode && isPlaying && timelinePosts.length > 0) {
      timelineIntervalRef.current = setInterval(() => {
        setCurrentTime(prev => {
          const next = prev + 1;
          if (next >= maxTime) {
            setIsPlaying(false);
            return maxTime;
          }
          
          // Play post at current time
          const postToPlay = timelinePosts[next];
          if (postToPlay) {
            const country = countries.find(c => c.id === postToPlay.country_id);
            const targetCountry = postToPlay.target_country_id ? 
              countries.find(c => c.id === postToPlay.target_country_id) : null;
            const hashtag = hashtags.find(h => h.id === postToPlay.hashtag_id);
            
            if (country) {
              if (targetCountry) {
                addFlyingBird(postToPlay, country, targetCountry, hashtag);
              } else {
                addAnimatedMarker(postToPlay, country, hashtag);
              }
            }
          }
          
          return next;
        });
      }, 1000 / playbackSpeed);
    } else {
      if (timelineIntervalRef.current) {
        clearInterval(timelineIntervalRef.current);
        timelineIntervalRef.current = null;
      }
    }

    return () => {
      if (timelineIntervalRef.current) {
        clearInterval(timelineIntervalRef.current);
      }
    };
  }, [timelineMode, isPlaying, playbackSpeed, timelinePosts, countries, hashtags, maxTime]);

  // Clear map when switching modes
  useEffect(() => {
    if (timelineMode && !realtimeEnabled) {
      // Clear existing markers when entering timeline mode
      Object.values(markersRef.current).forEach(marker => {
        mapInstance.current?.removeLayer(marker);
      });
      Object.values(flyingBirdsRef.current).forEach(bird => {
        mapInstance.current?.removeLayer(bird);
      });
      Object.values(speechBubblesRef.current).forEach(bubble => {
        mapInstance.current?.removeLayer(bubble);
      });
      markersRef.current = {};
      flyingBirdsRef.current = {};
      speechBubblesRef.current = {};
    }
  }, [timelineMode, realtimeEnabled]);
      wsRef.current = null;
      setIsConnected(false);
    }
  };

  const handleNewPost = (data) => {
    const { post, country, target_country, hashtag } = data;
    
    // Add post to state
    setPosts(prevPosts => [post, ...prevPosts.slice(0, 99)]); // Keep only latest 100 posts
    
    // Add post to timeline posts
    setTimelinePosts(prevPosts => [post, ...prevPosts]);
    
    // Update max time for timeline
    setMaxTime(prev => prev + 1);
    
    // Add flying bird animation if there's a target country
    if (mapInstance.current && country) {
      if (target_country) {
        addFlyingBird(post, country, target_country, hashtag);
      } else {
        addAnimatedMarker(post, country, hashtag);
      }
    }
  };

  const addFlyingBird = (post, sourceCountry, targetCountry, hashtag) => {
    if (!mapInstance.current) return;

    const sourceLatLng = [sourceCountry.latitude, sourceCountry.longitude];
    const targetLatLng = [targetCountry.latitude, targetCountry.longitude];
    
    // Create flying bird icon
    const birdIcon = L.divIcon({
      className: 'flying-bird',
      html: '🐦',
      iconSize: [30, 30],
      iconAnchor: [15, 15]
    });

    // Create bird marker
    const bird = L.marker(sourceLatLng, { icon: birdIcon }).addTo(mapInstance.current);
    
    // Calculate flight path and duration
    const distance = Math.sqrt(
      Math.pow(targetLatLng[0] - sourceLatLng[0], 2) + 
      Math.pow(targetLatLng[1] - sourceLatLng[1], 2)
    );
    const duration = Math.min(5000, Math.max(2000, distance * 100)); // 2-5 seconds
    
    // Animate bird flight
    let startTime = Date.now();
    const animateBird = () => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);
      
      if (progress < 1) {
        const currentLat = sourceLatLng[0] + (targetLatLng[0] - sourceLatLng[0]) * progress;
        const currentLng = sourceLatLng[1] + (targetLatLng[1] - sourceLatLng[1]) * progress;
        
        bird.setLatLng([currentLat, currentLng]);
        requestAnimationFrame(animateBird);
      } else {
        // Bird reached destination - remove bird and show speech bubble
        mapInstance.current.removeLayer(bird);
        showSpeechBubble(post, targetCountry, hashtag);
      }
    };
    
    // Store bird reference
    flyingBirdsRef.current[post.id] = bird;
    
    // Start animation
    requestAnimationFrame(animateBird);
  };

  const showSpeechBubble = (post, country, hashtag) => {
    if (!mapInstance.current) return;

    const { latitude, longitude } = country;
    
    // Create speech bubble marker
    const speechIcon = L.divIcon({
      className: 'speech-bubble-marker',
      html: `
        <div class="speech-bubble">
          <div class="bubble-content">
            <div class="bubble-header">
              <strong>@${post.username}</strong>
              <span class="bubble-time">${new Date(post.date).toLocaleTimeString()}</span>
            </div>
            <div class="bubble-text">${post.post_content}</div>
            <div class="bubble-meta">
              <span class="bubble-hashtag">${hashtag?.hashtag || ''}</span>
            </div>
          </div>
          <div class="bubble-tail"></div>
        </div>
      `,
      iconSize: [250, 120],
      iconAnchor: [125, 120]
    });

    const speechBubble = L.marker([latitude, longitude], { icon: speechIcon })
      .addTo(mapInstance.current);

    // Store speech bubble reference
    speechBubblesRef.current[post.id] = speechBubble;

    // Remove speech bubble after 2 minutes
    setTimeout(() => {
      if (speechBubblesRef.current[post.id]) {
        mapInstance.current.removeLayer(speechBubblesRef.current[post.id]);
        delete speechBubblesRef.current[post.id];
      }
    }, 120000); // 2 minutes
  };

  const addAnimatedMarker = (post, country, hashtag) => {
    if (!mapInstance.current) return;

    const { latitude, longitude } = country;
    
    // Create custom icon based on sentiment (if available)
    const iconColor = getSentimentColor(post.sentiment || 'neutral');
    
    const customIcon = L.divIcon({
      className: 'custom-marker',
      html: `
        <div class="marker-container animate-cyber-drop">
          <div class="marker-pin ${iconColor}">
            <div class="marker-pulse"></div>
            <div class="marker-glow"></div>
            <div class="marker-core"></div>
          </div>
          <div class="marker-beam"></div>
          <div class="marker-content">
            <div class="username">@${post.username}</div>
            <div class="hashtag">${hashtag?.hashtag || ''}</div>
          </div>
        </div>
      `,
      iconSize: [50, 50],
      iconAnchor: [25, 50]
    });

    const marker = L.marker([latitude, longitude], { icon: customIcon })
      .addTo(mapInstance.current);

    // Popup with post details
    const popupContent = `
      <div class="post-popup">
        <div class="post-header">
          <strong>@${post.username}</strong>
          <span class="post-time">${new Date(post.date).toLocaleTimeString()}</span>
        </div>
        <div class="post-content">${post.post_content}</div>
        <div class="post-meta">
          <span class="country">${country.country_name}</span>
          <span class="hashtag">${hashtag?.hashtag || ''}</span>
        </div>
      </div>
    `;
    
    marker.bindPopup(popupContent);

    // Store marker reference
    markersRef.current[post.id] = marker;

    // Remove marker after 30 seconds to prevent map clutter
    setTimeout(() => {
      if (markersRef.current[post.id]) {
        mapInstance.current.removeLayer(markersRef.current[post.id]);
        delete markersRef.current[post.id];
      }
    }, 30000);
  };

  const getSentimentColor = (sentiment) => {
    switch (sentiment) {
      case 'Positive': return 'sentiment-positive';
      case 'Negative': return 'sentiment-negative';
      default: return 'sentiment-neutral';
    }
  };

  // Load initial data
  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      // Initialize sample data first
      await axios.post(`${API}/initialize-data`);
      
      // Load all data
      const [postsRes, countriesRes, hashtagsRes, sentimentRes] = await Promise.all([
        axios.get(`${API}/posts?limit=50`),
        axios.get(`${API}/countries`),
        axios.get(`${API}/hashtags`),
        axios.get(`${API}/sentiment-analysis`)
      ]);

      setPosts(postsRes.data);
      setCountries(countriesRes.data);
      setHashtags(hashtagsRes.data);
      setSentimentAnalysis(sentimentRes.data);

    } catch (error) {
      console.error('Error loading initial data:', error);
    }
  };

  const getSentimentStats = () => {
    const stats = sentimentAnalysis.reduce((acc, item) => {
      acc[item.result] = (acc[item.result] || 0) + 1;
      return acc;
    }, {});
    
    return {
      positive: stats.Positive || 0,
      negative: stats.Negative || 0,
      neutral: stats.Neutral || 0
    };
  };

  const getCountryPostCounts = () => {
    return posts.reduce((acc, post) => {
      const country = countries.find(c => c.id === post.country_id);
      if (country) {
        acc[country.country_name] = (acc[country.country_name] || 0) + 1;
      }
      return acc;
    }, {});
  };

  const sentimentStats = getSentimentStats();
  const countryStats = getCountryPostCounts();

  return (
    <div className="app-container">
      {/* Header */}
      <div className="app-header">
        <div className="header-content">
          <div className="header-title">
            <Globe className="header-icon" />
            <h1>Global Post & Sentiment Analysis</h1>
          </div>
          <div className="header-controls">
            <div className="connection-status">
              <div className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}></div>
              <span>{isConnected ? 'Bağlı' : 'Bağlantı Kesildi'}</span>
            </div>
            <div className="realtime-toggle">
              <Switch
                id="realtime"
                checked={realtimeEnabled}
                onCheckedChange={setRealtimeEnabled}
              />
              <Label htmlFor="realtime">Gerçek Zamanlı</Label>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="main-content">
        {/* Left Sidebar - Controls */}
        <div className="sidebar-left">
          <Card className="control-panel">
            <CardHeader>
              <CardTitle className="panel-title">
                <Activity className="panel-icon" />
                Kontrol Paneli
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="filter-section">
                <h3 className="filter-title">Duygu Filtreleri</h3>
                <div className="filter-group">
                  <div className="filter-item">
                    <Switch
                      id="positive"
                      checked={showPositive}
                      onCheckedChange={setShowPositive}
                    />
                    <Label htmlFor="positive" className="sentiment-positive">Pozitif ({sentimentStats.positive})</Label>
                  </div>
                  <div className="filter-item">
                    <Switch
                      id="negative"
                      checked={showNegative}
                      onCheckedChange={setShowNegative}
                    />
                    <Label htmlFor="negative" className="sentiment-negative">Negatif ({sentimentStats.negative})</Label>
                  </div>
                  <div className="filter-item">
                    <Switch
                      id="neutral"
                      checked={showNeutral}
                      onCheckedChange={setShowNeutral}
                    />
                    <Label htmlFor="neutral" className="sentiment-neutral">Nötr ({sentimentStats.neutral})</Label>
                  </div>
                </div>
              </div>

              <Separator className="my-4" />

              <div className="stats-section">
                <h3 className="stats-title">
                  <BarChart3 className="stats-icon" />
                  İstatistikler
                </h3>
                <div className="stats-grid">
                  <div className="stat-item">
                    <MessageSquare className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{posts.length}</div>
                      <div className="stat-label">Toplam Post</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <MapPin className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{countries.length}</div>
                      <div className="stat-label">Ülke</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <Hash className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{hashtags.length}</div>
                      <div className="stat-label">Hashtag</div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Top Countries */}
          <Card className="top-countries">
            <CardHeader>
              <CardTitle className="panel-title">
                <TrendingUp className="panel-icon" />
                En Aktif Ülkeler
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="country-list">
                {Object.entries(countryStats)
                  .sort(([,a], [,b]) => b - a)
                  .slice(0, 5)
                  .map(([country, count]) => (
                    <div key={country} className="country-item">
                      <span className="country-name">{country}</span>
                      <Badge variant="secondary">{count}</Badge>
                    </div>
                  ))
                }
              </ScrollArea>
            </CardContent>
          </Card>
        </div>

        {/* Center - Map */}
        <div className="map-container">
          <div ref={mapRef} className="world-map"></div>
          <div className="map-overlay">
            <div className="map-legend">
              <div className="legend-item">
                <div className="legend-marker sentiment-positive"></div>
                <span>Pozitif</span>
              </div>
              <div className="legend-item">
                <div className="legend-marker sentiment-negative"></div>
                <span>Negatif</span>
              </div>
              <div className="legend-item">
                <div className="legend-marker sentiment-neutral"></div>
                <span>Nötr</span>
              </div>
            </div>
          </div>
          
          {/* Timeline Controls */}
          <div className="timeline-container">
            <div className="timeline-controls">
              <Button
                onClick={() => setTimelineMode(!timelineMode)}
                variant={timelineMode ? "default" : "outline"}
                size="sm"
              >
                {timelineMode ? "Canlı Mod" : "Zaman Çubuğu"}
              </Button>
              
              {timelineMode && (
                <>
                  <Button
                    onClick={() => setIsPlaying(!isPlaying)}
                    variant="outline"
                    size="sm"
                  >
                    {isPlaying ? "⏸️" : "▶️"}
                  </Button>
                  
                  <Button
                    onClick={() => setCurrentTime(Math.max(0, currentTime - 10))}
                    variant="outline"
                    size="sm"
                  >
                    ⏪
                  </Button>
                  
                  <Button
                    onClick={() => setCurrentTime(Math.min(maxTime, currentTime + 10))}
                    variant="outline"
                    size="sm"
                  >
                    ⏩
                  </Button>
                  
                  <select
                    value={playbackSpeed}
                    onChange={(e) => setPlaybackSpeed(parseFloat(e.target.value))}
                    className="speed-select"
                  >
                    <option value={0.5}>0.5x</option>
                    <option value={1}>1x</option>
                    <option value={2}>2x</option>
                    <option value={4}>4x</option>
                  </select>
                </>
              )}
            </div>
            
            {timelineMode && (
              <div className="timeline-slider">
                <input
                  type="range"
                  min={0}
                  max={maxTime}
                  value={currentTime}
                  onChange={(e) => setCurrentTime(parseInt(e.target.value))}
                  className="timeline-range"
                />
                <div className="timeline-info">
                  <span>Zaman: {currentTime} / {maxTime}</span>
                  <span>Hız: {playbackSpeed}x</span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Sidebar - Posts Feed */}
        <div className="sidebar-right">
          <Card className="posts-feed">
            <CardHeader>
              <CardTitle className="panel-title">
                <MessageSquare className="panel-icon" />
                Canlı Post Akışı
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="posts-list">
                {posts.slice(0, 20).map(post => {
                  const country = countries.find(c => c.id === post.country_id);
                  const hashtag = hashtags.find(h => h.id === post.hashtag_id);
                  
                  return (
                    <div key={post.id} className="post-item">
                      <div className="post-header">
                        <div className="post-user">
                          <Users className="user-icon" />
                          <span className="username">@{post.username}</span>
                        </div>
                        <div className="post-meta">
                          <span className="post-country">{country?.country_name}</span>
                          <span className="post-time">
                            {new Date(post.date).toLocaleTimeString()}
                          </span>
                        </div>
                      </div>
                      <div className="post-content">
                        {post.post_content}
                      </div>
                      <div className="post-footer">
                        {hashtag && (
                          <Badge variant="outline" className="hashtag-badge">
                            {hashtag.hashtag}
                          </Badge>
                        )}
                      </div>
                    </div>
                  );
                })}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default App;