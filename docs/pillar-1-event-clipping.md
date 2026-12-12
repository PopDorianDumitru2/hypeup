# Pillar I — AI event clipping

HypeUp helps users find moments in event footage and turn them into short, editable clips for social media.

See the [implementation research](pillar-1/implementation-research.md) and [Pillar I status tracker](pillar-1/STATUS.md) for options, costs and current work.

## Requirements

1. **Find moments by purpose.** Let the user choose between finding interesting event moments and finding moments in which the brand appears.
2. **Cut and reframe clips.** Let the AI agent extract a clip from the source footage and reframe it for the intended output.
3. **Combine footage.** Let the agent mix video segments into a single clip. The rules for combining footage remain open.
4. **Use audio and video signals to find moments.**

   | Signal | What to look for |
   | --- | --- |
   | Crowd noise | Peaks in crowd noise or crowd noise above its usual level. |
   | Artist speech | Moments when the artist speaks, with sentiment analysis to help identify notable remarks. |
   | Event moments | The artist entering or leaving the stage, and emotional moments during the event. |
   | Song matching | When a song is playing and where its chorus falls. |
   | Visual peaks | Striking visual moments such as fireworks. |
   | Human connection | Moments of meaningful interaction between people. |
   | Meme potential | Moments that could work as memes or be shared for their humor or reactions. |
   | Audio proximity | The notes call for an audio proximity signal. Define what proximity measures and how it affects clip selection. |

5. **Keep clips short.** Produce clips 7–15 seconds long and allow a hook at the beginning.
6. **Provide an editable timeline.** Show the suggested clips on a timeline where the user can review and edit them.
7. **Support live events.** Support live event footage in the clipping workflow. Specify the supported inputs and when clip suggestions should become available.

## Future work

- Verify image quality during clip selection.
- Automatically publish clips to social platforms.
