// Smoke test with Three.js in a local Chromium web page. All HTTP is intercepted.
const fs = require('node:fs')
const path = require('node:path')
const { createRequire } = require('node:module')
const cwd = __dirname
const cache = path.join(cwd, 'renders/scratch')
fs.mkdirSync(cache, {recursive: true})
Object.assign(process.env, {
  TMPDIR:cache, HOME:cache, XDG_CONFIG_HOME:cache, XDG_CACHE_HOME:cache,
  LD_LIBRARY_PATH:cache + ':' + (process.env.LD_LIBRARY_PATH || '')
})
const pkgs = createRequire(path.join(cwd, 'renders/validator/package.json'))
const puppeteer = pkgs('puppeteer-core')
const chromium = pkgs('@sparticuz/chromium')
const inventory = require('./inventory.json')
const files = new Set(inventory.map(row => row[0]))
const modules = path.join(cwd, 'renders/validator/node_modules/three')
const html = `<!DOCTYPE html><meta charset="utf-8">
<style>body{margin:0;display:grid;grid-template-columns:repeat(3,1fr)}img{display:block;width:100%}</style>
<script type="importmap">{"imports":{"three":"/build/three.module.js","three/addons/":"/examples/jsm/"}}</script><body>`

async function check() {
  const browser = await puppeteer.launch({
    executablePath: await chromium.executablePath(),
    args: [...chromium.args, '--enable-unsafe-swiftshader'],
    userDataDir:path.join(cache, 'smoke'), headless:'shell'
  })
  try {
    const page = await browser.newPage()
    await page.setViewport({width:1440, height:864, deviceScaleFactor:1})
    await page.setRequestInterception(true)
    page.on('request', request => {
      const url = new URL(request.url())
      const name = url.pathname.slice(1)
      if (url.protocol === 'blob:') return request.continue()
      if (url.host !== 'traffic.invalid') return request.abort()
      if (!name) return request.respond({contentType:'text/html',body:html})
      if (files.has(name)) return request.respond({contentType:'model/gltf-binary',body:fs.readFileSync(path.join(cwd,name))})
      if (/^(build|examples\/jsm)\/[a-zA-Z0-9./_-]+\.js$/.test(name)) {
        return request.respond({contentType:'text/javascript',body:fs.readFileSync(path.join(modules,name))})
      }
      return request.abort()
    })
    page.on('pageerror', err => console.error(err))
    page.on('console', msg => { if(msg.type()==='error') console.error(msg.text()) })
    await page.goto('http://traffic.invalid/')
    const report = await page.evaluate(async rows => {
      const T = await import('three')
      const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js')
      const {RoomEnvironment} = await import('three/addons/environments/RoomEnvironment.js')
      const renderer = new T.WebGLRenderer({antialias:true, preserveDrawingBuffer:true})
      renderer.setSize(480,288)
      renderer.toneMapping = T.ACESFilmicToneMapping
      const context = renderer.getContext()
      const pmrem = new T.PMREMGenerator(renderer)
      const environment = pmrem.fromScene(new RoomEnvironment(),0.03).texture
      const loader = new GLTFLoader()
      const results = []
      for (const [name, , triangles] of rows) {
        const {scene:model} = await loader.loadAsync('/'+name)
        const scene = new T.Scene()
        scene.background = new T.Color(0xb6c4ca)
        scene.environment = environment
        scene.environmentIntensity = .46
        const key = new T.DirectionalLight(0xffecd2, 3.2)
        key.position.set(-2,5,-3)
        scene.add(model, key, new T.HemisphereLight(0xe5f0ff,0x786856,.92))
        const bounds = new T.Box3().setFromObject(model, true)
        const centre = bounds.getCenter(new T.Vector3())
        const camera = new T.PerspectiveCamera(25,480/288,.04,80)
        const view = new T.Vector3(-1.2,.33,-1.45).normalize()
        const points = []
        let hasPaint=false, wheels=0, count=0
        model.traverse(o => {
          if (o.name.startsWith('wheel_') && o.parent.name === 'body') wheels++
          if (!o.isMesh) return
          if (o.material.name === 'paint') hasPaint = true
          count += o.geometry.index.count / 3
          const pos = o.geometry.attributes.position
          for(let i=0;i<pos.count;i++) points.push(new T.Vector3().fromBufferAttribute(pos,i).applyMatrix4(o.matrixWorld))
        })
        if (!hasPaint || wheels<4 || count!==triangles ||
            !['body','lights_head','lights_brake'].every(n=>model.getObjectByName(n))) throw Error('Bad scene '+name)
        camera.position.copy(centre).addScaledVector(view,25)
        camera.lookAt(centre)
        const inv=camera.quaternion.clone().invert()
        let d=0
        for(const p of points) {
          p.sub(centre).applyQuaternion(inv)
          d=Math.max(d,p.z+Math.max(Math.abs(p.x)/camera.aspect, Math.abs(p.y))*1.095/Math.tan(camera.fov*Math.PI/360))
        }
        camera.position.copy(centre).addScaledVector(view,d)
        renderer.render(scene,camera)
        const error = context.getError()
        if(error || renderer.info.render.triangles < count) throw Error('Draw failed '+name+' '+error)
        const picture = new Image()
        picture.src=renderer.domElement.toDataURL()
        await picture.decode()
        document.body.appendChild(picture)
        results.push({name,triangles:count,wheels,calls:renderer.info.render.calls,error})
      }
      return {three:T.REVISION,api:context.getParameter(context.VERSION),results}
    }, inventory)
    console.log(report)
    fs.writeFileSync('browser.json',JSON.stringify(report,null,2)+'\n')
    await page.screenshot({path:'webgl.jpg',quality:94})
  } finally {
    await browser.close()
  }
}
check().catch(e=>{console.error(e);process.exitCode=1})
