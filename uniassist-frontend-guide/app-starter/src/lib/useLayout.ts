// NOT compile-checked here (needs react-native installed). Verify after `npx create-expo-app`.
import { useWindowDimensions } from 'react-native';
import { breakpoints, maxContentWidth } from '../theme/tokens';

export function useLayout() {
  const { width } = useWindowDimensions();
  const isDesktop = width >= breakpoints.desktop;
  const isTablet = width >= breakpoints.tablet && !isDesktop;
  const contentMaxWidth = isDesktop ? maxContentWidth.chat : isTablet ? maxContentWidth.tablet : width;
  return { width, isDesktop, isTablet, isPhone: !isDesktop && !isTablet, contentMaxWidth };
}
