import { useMemo, useState, useEffect } from 'react';

const UniverseMap = ({ people, onPersonClick, suggestions = [], onInteractionAnimated }) => {
  const [animatingPlanet, setAnimatingPlanet] = useState(null);
  
  // Deterministic hash function for consistent positioning
  const hashCode = (str) => {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
      const char = str.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash;
    }
    return Math.abs(hash);
  };

  // Get orbit duration based on zone (outer = slower, inner = faster)
  const getOrbitDuration = (zone, index) => {
    const baseDuration = zone === 'inner' ? 20 : zone === 'goldilocks' ? 35 : 50;
    // Add slight variation based on index
    return baseDuration + (index % 5) * 2;
  };

  // Get starting angle based on person ID for variety
  const getStartAngle = (personId) => {
    return (hashCode(personId) % 360);
  };

  // Calculate positions for people based on their gravity scores
  const planetPositions = useMemo(() => {
    const positions = [];
    const innerRadius = 75;   // Inner circle
    const midRadius = 140;    // Goldilocks zone
    const outerRadius = 205;  // Outer rim
    
    // Group people by orbit zone
    const inner = people.filter(p => p.gravity_score >= 60);
    const goldilocks = people.filter(p => p.gravity_score >= 30 && p.gravity_score < 60);
    const outer = people.filter(p => p.gravity_score < 30);
    
    // Position inner circle planets
    inner.forEach((person, i) => {
      positions.push({
        ...person,
        radius: innerRadius,
        size: 44,
        zone: 'inner',
        orbitDuration: getOrbitDuration('inner', i),
        startAngle: getStartAngle(person.id),
        orbitIndex: i,
        totalInOrbit: inner.length
      });
    });
    
    // Position goldilocks zone planets
    goldilocks.forEach((person, i) => {
      positions.push({
        ...person,
        radius: midRadius,
        size: 38,
        zone: 'goldilocks',
        orbitDuration: getOrbitDuration('goldilocks', i),
        startAngle: getStartAngle(person.id),
        orbitIndex: i,
        totalInOrbit: goldilocks.length
      });
    });
    
    // Position outer rim planets
    outer.forEach((person, i) => {
      positions.push({
        ...person,
        radius: outerRadius,
        size: 32,
        zone: 'outer',
        orbitDuration: getOrbitDuration('outer', i),
        startAngle: getStartAngle(person.id),
        orbitIndex: i,
        totalInOrbit: outer.length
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
    if (score >= 70) return 'glow-high';
    if (score >= 40) return 'glow-medium';
    return 'glow-low';
  };

  const isSuggested = (personId) => {
    return suggestions.some(s => s.id === personId);
  };

  // Trigger animation when a planet is clicked (for interaction feedback)
  const triggerInteractionAnimation = (planetId) => {
    setAnimatingPlanet(planetId);
    setTimeout(() => setAnimatingPlanet(null), 1500);
  };

  return (
    <div className="absolute inset-0 flex items-center justify-center overflow-hidden perspective-1000">
      {/* 3D Container */}
      <div className="universe-container relative" style={{ 
        transformStyle: 'preserve-3d',
        transform: 'rotateX(60deg)',
        width: '500px',
        height: '500px'
      }}>
        
        {/* Orbit rings - now as actual circles */}
        <div className="orbit-ring-3d orbit-ring-inner-3d" />
        <div className="orbit-ring-3d orbit-ring-goldilocks-3d" />
        <div className="orbit-ring-3d orbit-ring-outer-3d" />
        
        {/* Sun (User) - stays flat */}
        <div 
          className="absolute sun w-14 h-14 rounded-full z-30"
          style={{ 
            left: '50%', 
            top: '50%', 
            transform: 'translate(-50%, -50%) rotateX(-60deg)',
          }}
          data-testid="universe-sun"
        >
          <div className="absolute inset-0 rounded-full animate-sun-pulse" />
        </div>
        
        {/* Orbiting Planets */}
        {planetPositions.map((planet, index) => {
          // Calculate initial position offset based on index to spread planets
          const angleOffset = planet.totalInOrbit > 1 
            ? (planet.orbitIndex / planet.totalInOrbit) * 360 
            : planet.startAngle;
          
          return (
            <div
              key={planet.id}
              className="planet-orbit-path"
              style={{
                position: 'absolute',
                width: planet.radius * 2,
                height: planet.radius * 2,
                left: `calc(50% - ${planet.radius}px)`,
                top: `calc(50% - ${planet.radius}px)`,
                animation: `orbit3d ${planet.orbitDuration}s linear infinite`,
                animationDelay: `-${(angleOffset / 360) * planet.orbitDuration}s`,
              }}
            >
              <button
                onClick={() => {
                  triggerInteractionAnimation(planet.id);
                  onPersonClick(planet);
                }}
                className={`
                  planet-3d absolute rounded-full cursor-pointer
                  ${getPlanetClass(planet)}
                  ${getGlowClass(planet.gravity_score)}
                  ${isSuggested(planet.id) ? 'ring-2 ring-amber-400 ring-offset-2 ring-offset-transparent' : ''}
                  ${animatingPlanet === planet.id ? 'animate-interaction-boost' : ''}
                  hover:scale-125 active:scale-95 transition-transform
                `}
                style={{
                  width: planet.size,
                  height: planet.size,
                  top: 0,
                  left: `calc(50% - ${planet.size / 2}px)`,
                  transform: 'rotateX(-60deg)',
                  zIndex: 20,
                }}
                data-testid={`planet-${planet.id}`}
              >
                {/* Planet label - counter-rotate to stay readable */}
                <div 
                  className="absolute left-1/2 -translate-x-1/2 whitespace-nowrap pointer-events-none"
                  style={{ top: planet.size + 6 }}
                >
                  <span className={`text-xs font-medium drop-shadow-lg ${
                    planet.zone === 'inner' ? 'text-white' :
                    planet.zone === 'goldilocks' ? 'text-slate-300' : 'text-slate-400'
                  }`}>
                    {planet.name}
                  </span>
                </div>
                
                {/* Gravity percentage indicator */}
                <div className="absolute -bottom-6 left-1/2 -translate-x-1/2 text-[10px] text-slate-500">
                  {Math.round(planet.gravity_score)}%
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
          );
        })}
      </div>
      
      {/* Zone labels - outside 3D container */}
      <div className="absolute text-[10px] text-amber-500/50 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 50px)' }}>
        Inner Circle
      </div>
      <div className="absolute text-[10px] text-violet-500/40 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 100px)' }}>
        Goldilocks Zone
      </div>
      <div className="absolute text-[10px] text-slate-500/30 font-medium uppercase tracking-widest z-40"
        style={{ top: 'calc(50% - 150px)' }}>
        Outer Rim
      </div>
    </div>
  );
};

export default UniverseMap;
