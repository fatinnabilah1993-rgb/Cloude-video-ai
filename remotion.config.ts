import { Config } from "@remotion/cli/config";

// Use a locally installed Chrome headless shell instead of downloading one.
// Override with REMOTION_BROWSER_EXECUTABLE if your machine keeps it elsewhere.
const browser =
  process.env.REMOTION_BROWSER_EXECUTABLE ?? "/opt/pw-browsers/chromium_headless_shell";
Config.setBrowserExecutable(browser);
