import { useVideoConfig } from "remotion";
import { REF_W } from "./theme";

/**
 * Factor that maps the 1080-reference design tokens onto the real frame.
 * Every size, gap and offset in a template multiplies by this, so the same
 * composition reads identically at 720, 1080 or 1440 wide.
 */
export const useScale = () => {
  const { width } = useVideoConfig();
  return width / REF_W;
};
