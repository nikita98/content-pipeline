// Remotion CLI config: applies to `remotion studio`, `render` and `still`.
// https://www.remotion.dev/docs/config
import {Config} from '@remotion/cli/config';

Config.setEntryPoint('./src/index.ts');
// JPEG frames are faster than PNG; PNG is only needed for transparent output.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(90);
Config.setOverwriteOutput(true);
Config.setPixelFormat('yuv420p');
// Without it the H.264 stream is flagged full range (ffprobe: yuvj420p, color_range=pc);
// bt709 gives yuv420p, tv range, bt709 tags.
Config.setColorSpace('bt709');
