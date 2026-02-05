import { useMemo, useState } from 'react';

const UniverseMap = ({ people, onPersonClick, suggestions = [] }) => {
  const [animatingPlanet, setAnimatingPlanet] = useState(null);
  
  // Max distance from sun - scaled to fit mobile screens
  // 0% gravity = MAX_DISTANCE (farthest)
  // 100% gravity = MIN_DISTANCE (closest to sun)
  const MAX_DISTANCE = 180; // Reduced from 280 to fit mobile
  const MIN_DISTANCE = 50;  // Reduced from 60
  const SUN_RADIUS = 28;

  // Calculate distance based on gravity score
  const getDistanceFromGravity = (gravityScore) => {
    const clampedScore = Math.max(0, Math.min(100, gravityScore));
    // Inverse relationship: higher gravity = closer to sun
    const distance = MAX_DISTANCE - ((clampedScore / 100) * (MAX_DISTANCE - MIN_DISTANCE));
    return Math.round(distance);
  };

  // Get orbit duration - slower for outer orbits, faster for inner
  const getOrbitDuration = (distance) => {
    // Outer planets (farther) orbit slower, inner (closer) orbit faster
    // Range: 60s for closest to 100s for farthest - SLOWER overall
    const normalizedDistance = (distance - MIN_DISTANCE) / (MAX_DISTANCE - MIN_DISTANCE);
    return 60 + (normalizedDistance * 40); // 60-100 seconds (slower animation)
  };

  // Calculate positions for people based on their gravity scores
  const planetPositions = useMemo(() => {
    // Filter out people with negative gravity (they shouldn't be visible)
    const visiblePeople = people.filter(p => p.gravity_score >= 0);
    
    const positions = [];
    const totalPeople = visiblePeople.length;
    
    visiblePeople.forEach((person, i) => {
      const gravityScore = person.gravity_score || 0;
      const distance = getDistanceFromGravity(gravityScore);
      
      // Spread planets evenly around the orbit initially
      const angleOffset = totalPeople > 0 ? (i / totalPeople) * 360 : 0;
      
      positions.push({
        ...person,
        distance: distance,
        size: 40, // Slightly smaller for less congestion
        orbitDuration: getOrbitDuration(distance),
        angleOffset: angleOffset,
        displayDistance: MAX_DISTANCE - distance, // For display: 0 = farthest, 130 = closest
      });
    });
    
    return positions;
  }, [people]);

  const getPlanetClass = (person) => {
    if (person.relationship_type === 'partner') return 'planet-partner';
    const archetype = (person.archetype || 'anchor').toLowerCase();
    return `planet-${archetype}`;
  };

  const getGlowClass = (score) => {
    if (score >= 60) return 'glow-high';
    if (score >= 30) return 'glow-medium';
    return 'glow-low';
  };

  const isSuggested = (personId) => {
    return suggestions.some(s => s.id === personId);
  };

  // Trigger animation when a planet is clicked
  const handlePlanetClick = (planet, e) => {
    e.stopPropagation();
    setAnimatingPlanet(planet.id);
    setTimeout(() => setAnimatingPlanet(null), 1500);
    onPersonClick(planet);
  };

  // Get zone name based on gravity
  const getZoneName = (gravityScore) => {
    if (gravityScore >= 60) return 'Inner Circle';
    if (gravityScore >= 30) return 'Goldilocks Zone';
    return 'Outer Rim';
  };

  return (
    <div className="absolute inset-0 flex items-center justify-center overflow-hidden">
      {/* Universe Container - NO 3D transform for better tap accuracy */}
      <div 
        className="universe-container relative" 
        style={{ 
          width: '600px',
          height: '600px',
        }}
        data-testid="universe-container"
      >
        
        {/* Orbit rings - decorative zones */}
        <div className="orbit-ring-flat orbit-ring-outer-flat" />
        <div className="orbit-ring-flat orbit-ring-goldilocks-flat" />
        <div className="orbit-ring-flat orbit-ring-inner-flat" />
        
        {/* Sun (User) - center */}
        <div 
          className="absolute sun w-14 h-14 rounded-full z-30"
          style={{ 
            left: '50%', 
            top: '50%', 
            transform: 'translate(-50%, -50%)',
          }}
          data-testid="universe-sun"
        >
          <div className="absolute inset-0 rounded-full animate-sun-pulse" />
          <div className="absolute -bottom-6 left-1/2 -translate-x-1/2 text-[10px] text-amber-400/70 whitespace-nowrap">
            YOU
          </div>
        </div>
        
        {/* Orbiting Planets - each on its own orbit path */}
        {planetPositions.map((planet) => (
          <div
            key={planet.id}
            className="planet-orbit-container"
            style={{
              position: 'absolute',
              width: planet.distance * 2,
              height: planet.distance * 2,
              left: `calc(50% - ${planet.distance}px)`,
              top: `calc(50% - ${planet.distance}px)`,
              animation: `orbitFlat ${planet.orbitDuration}s linear infinite`,
              animationDelay: `-${(planet.angleOffset / 360) * planet.orbitDuration}s`,
              zIndex: 20,
            }}
          >
            {/* Planet Button - positioned at top of orbit, upright */}
            <button
              onClick={(e) => handlePlanetClick(planet, e)}
              className={`
                planet-button absolute rounded-full cursor-pointer
                ${getPlanetClass(planet)}
                ${getGlowClass(planet.gravity_score)}
                ${isSuggested(planet.id) ? 'ring-2 ring-amber-400 ring-offset-2 ring-offset-transparent' : ''}
                ${animatingPlanet === planet.id ? 'animate-interaction-boost-flat' : ''}
                hover:scale-110 active:scale-95 transition-transform duration-200
              `}
              style={{
                width: planet.size,
                height: planet.size,
                top: 0,
                left: `calc(50% - ${planet.size / 2}px)`,
                // Counter-rotate to keep planet upright while orbiting
                animation: `counterRotate ${planet.orbitDuration}s linear infinite`,
                animationDelay: `-${(planet.angleOffset / 360) * planet.orbitDuration}s`,
              }}
              data-testid={`planet-${planet.id}`}
            >
              {/* Planet Name Label */}
              <div 
                className="absolute left-1/2 -translate-x-1/2 whitespace-nowrap pointer-events-none"
                style={{ top: planet.size + 4 }}
              >
                <span className="text-xs font-medium drop-shadow-lg text-white">
                  {planet.name}
                </span>
              </div>
              
              {/* Gravity percentage + Distance indicator */}
              <div className="absolute -bottom-8 left-1/2 -translate-x-1/2 text-[9px] text-slate-400 whitespace-nowrap flex flex-col items-center gap-0.5">
                <span className="text-amber-400/80">{Math.round(planet.gravity_score)}%</span>
                <span className="text-slate-500">{planet.distance}px</span>
              </div>
              
              {/* Suggested indicator */}
              {isSuggested(planet.id) && (
                <div className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-amber-400 flex items-center justify-center animate-pulse">
                  <span className="text-[8px] text-slate-900 font-bold">!</span>
                </div>
              )}
              
              {/* Partner badge */}
              {planet.relationship_type === 'partner' && (
                <div className="absolute -bottom-1 -right-1 text-xs">💞</div>
              )}
            </button>
          </div>
        ))}
      </div>
      
      {/* Zone labels - outside container */}
      <div className="absolute text-[10px] text-amber-500/50 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 55px)' }}>
        Inner Circle
      </div>
      <div className="absolute text-[10px] text-violet-500/40 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 105px)' }}>
        Goldilocks Zone
      </div>
      <div className="absolute text-[10px] text-slate-500/30 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 160px)' }}>
        Outer Rim
      </div>
      
      {/* Hidden planets notice */}
      {people.filter(p => p.gravity_score < 0).length > 0 && (
        <div className="absolute bottom-24 left-1/2 -translate-x-1/2 text-xs text-red-400/60 bg-slate-900/50 px-3 py-1 rounded-full">
          {people.filter(p => p.gravity_score < 0).length} planet(s) hidden (negative gravity)
        </div>
      )}
    </div>
  );
};

export default UniverseMap;
