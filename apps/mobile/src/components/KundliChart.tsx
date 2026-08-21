import React from 'react';
import { View, StyleSheet, Dimensions, Text } from 'react-native';
import Svg, { Line, Polygon } from 'react-native-svg';
import { darkColors } from '../theme';

interface HouseData {
  houseNumber: number; // 1-12
  sign: number;
  planets: string[]; // e.g. ["Sun", "Moon"]
}

interface KundliChartProps {
  houses: Record<number, HouseData>;
  size?: number;
}

export function KundliChart({ houses, size = 320 }: KundliChartProps) {
  const S = size;
  const H = S / 2;

  // The 12 houses in North Indian style Kundli are positioned in specific geometric zones.
  // House 1 is top middle diamond.
  // We will calculate centers for text placement.
  const houseCenters: Record<number, { x: number; y: number }> = {
    1: { x: H, y: H / 2 },
    2: { x: H / 2, y: H / 4 },
    3: { x: H / 4, y: H / 2 },
    4: { x: H / 2, y: H },
    5: { x: H / 4, y: S - H / 2 },
    6: { x: H / 2, y: S - H / 4 },
    7: { x: H, y: S - H / 2 },
    8: { x: S - H / 2, y: S - H / 4 },
    9: { x: S - H / 4, y: S - H / 2 },
    10: { x: S - H / 2, y: H },
    11: { x: S - H / 4, y: H / 2 },
    12: { x: S - H / 2, y: H / 4 },
  };

  const lineStroke = darkColors.border.focus;

  return (
    <View style={[styles.container, { width: S, height: S }]}>
      <Svg width={S} height={S}>
        {/* Outer Box */}
        <Polygon points={`0,0 ${S},0 ${S},${S} 0,${S}`} fill="none" stroke={lineStroke} strokeWidth="1" />
        {/* Diagonals */}
        <Line x1="0" y1="0" x2={S} y2={S} stroke={lineStroke} strokeWidth="1" />
        <Line x1={S} y1="0" x2="0" y2={S} stroke={lineStroke} strokeWidth="1" />
        {/* Inner Diamond */}
        <Polygon points={`${H},0 ${S},${H} ${H},${S} 0,${H}`} fill="none" stroke={lineStroke} strokeWidth="1" />
      </Svg>
      
      {/* Absolute positioned text for houses */}
      {Object.entries(houseCenters).map(([h, pos]) => {
        const houseNum = parseInt(h, 10);
        const data = houses[houseNum] || { sign: '', planets: [] };
        
        return (
          <View key={h} style={[styles.houseContainer, { left: pos.x - 25, top: pos.y - 25 }]}>
             <Text style={styles.signText}>{data.sign}</Text>
             {data.planets.map((p, i) => (
                <Text key={i} style={styles.planetText}>
                  {p.substring(0, 2)}
                </Text>
             ))}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    position: 'relative',
    backgroundColor: darkColors.bg.sunken,
    alignSelf: 'center',
    marginVertical: 16,
  },
  houseContainer: {
    position: 'absolute',
    width: 50,
    height: 50,
    justifyContent: 'center',
    alignItems: 'center',
    // backgroundColor: 'rgba(255,0,0,0.1)', // debug
  },
  signText: {
    color: darkColors.text.tertiary,
    fontSize: 10,
    fontWeight: '600',
    marginBottom: 2,
  },
  planetText: {
    color: darkColors.chart.luminary,
    fontSize: 11,
    fontWeight: 'bold',
  },
});
