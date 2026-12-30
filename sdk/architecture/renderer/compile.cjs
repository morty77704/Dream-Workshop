// Read data only. Use the same compiler and catalog as inspect.cjs.
const {geometry, catalog} = require('../inspect.cjs')
try {
  const plan = JSON.parse(require('node:fs').readFileSync(0,'utf8'))
  const {house:project} = geometry.compile(plan,catalog)
  const counts = plan.levels.map(level=>level.rooms.map(room=>room.items?.length ?? 0))
  process.stdout.write(JSON.stringify({project,counts}))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
