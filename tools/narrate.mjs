// Optional local voice track. Install kokoro-js in a separate working directory.
// Usage and model credits in docs/DEMO.md.
import { KokoroTTS } from 'kokoro-js'
import { mkdir, readFile, writeFile, stat } from 'node:fs/promises'
import { join } from 'node:path'

const [, , file, folder] = process.argv
if (!file || !folder) throw Error('Pass the path to demo.json and a folder for WAV files.')
const cues = JSON.parse(await readFile(file, 'utf8'))
await mkdir(folder, { recursive: true })
const repository = 'onnx-community/Kokoro-82M-v1.0-ONNX'
const options = { dtype: 'q8', device: 'cpu' }
const voice = 'af_heart'
const speed = 1.035
const pronounce = text => text.replaceAll('MĒTIS', 'Mee tiss')
  .replaceAll('Cloud9', 'Cloud Nine').replaceAll('Yeon', 'Yun')
  .replaceAll('Neeko', 'Nee-ko').replaceAll('Wukong', 'Woo Kong')
  .replaceAll('Xin Zhao', 'Shin Jow').replaceAll('Xin', 'Shin')
  .replaceAll('Gragas', 'Grag us').replaceAll('Naafiri', 'Nahfeeri')
  .replaceAll('’', "'")
let model
for (const [i, cue] of cues.entries()) {
  const text = cue.speech || pronounce(cue.caption)
  const stem = join(folder, String(i+1).padStart(2, '0'))
  const sig = JSON.stringify({ repository, options, text, voice, speed }, null, 2)
  if (await readFile(stem+'.json', 'utf8').catch(() => null) === sig &&
      (await stat(stem+'.wav').catch(() => null))?.size > 44) continue
  model ??= await KokoroTTS.from_pretrained(repository, options)
  const speech = await model.generate(text, { voice, speed })
  await speech.save(stem+'.wav')
  await writeFile(stem+'.json', sig)
  console.log(i+1, (speech.audio.length / speech.sampling_rate).toFixed(2), text)
}
