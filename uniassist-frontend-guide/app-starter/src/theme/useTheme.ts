// NOT compile-checked here (needs react-native installed). Verify after `npx create-expo-app`.
import { useColorScheme } from 'react-native';
import { colors, type Colors, type ThemeName } from './tokens';

export function useTheme(): { name: ThemeName; c: Colors } {
  const scheme = useColorScheme();
  const name: ThemeName = scheme === 'dark' ? 'dark' : 'light';
  return { name, c: colors[name] };
}
