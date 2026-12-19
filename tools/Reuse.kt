// Independent replay of the six fixed openings. See docs/WORKFLOW.md.
// Input contains roles, tactical labels and prepared pairs, never a list of answers.
internal data class Duo(val top: String, val jungle: String) {
    fun blocked(names: Set<String>) = top in names || jungle in names
    override fun toString() = "$top|$jungle"
}

private data class Order(val third: String, val fourth: String)
internal data class Reply(val pair: Duo, val possible: Set<String>, val losses: Set<String>) {
    // Cloud9 has to choose once, before Liquid's last pick. An impossible ending is not a win.
    fun works(bans: Set<String>) = !pair.blocked(bans) && possible.any { it !in bans } && bans.containsAll(losses)
}

private class Board(private val rows: Map<String, List<String>>) {
    private val own = rows.getValue("owner")
    private val opposing = rows.getValue("liquid")
    private val free = rows.getValue("free").toSet()
    private val targets = rows.getValue("bans")
    private val relevant = listOf("top", "jungle", "enemyTop", "enemyJungle", "enemyBot")
        .flatMap { rows.getValue(it) }.toSet()
    private val neutral = (free - relevant).sorted()
    private fun count(players: List<String>, job: String) = players.count { it in rows.getValue(job) }
    private fun five(pair: Duo) = own + pair.top + pair.jungle

    val cards = buildList {
        for (t in rows.getValue("top")) for (j in rows.getValue("jungle")) {
            val pair = Duo(t, j)
            val team = five(pair)
            if (team.distinct().size == 5 && count(team, "start") >= 2 && count(team, "zone") > 0) add(pair)
        }
    }

    // A role-complete triple contributes all six orders. Roles can flex between turns.
    private val orders = buildMap<Order, MutableSet<String>> {
        for (t in rows.getValue("enemyTop")) for (j in rows.getValue("enemyJungle")) for (b in rows.getValue("enemyBot")) {
            val three = setOf(t, j, b)
            if (three.size != 3) continue
            for (first in three) for (next in three - first) {
                getOrPut(Order(first, next)) { mutableSetOf() }.add((three - first - next).single())
            }
        }
    }

    private fun replies(order: Order, endings: Set<String>, follows: Boolean): List<Reply> {
        val taken = setOf(order.third, order.fourth)
        return cards.filterNot { it.blocked(taken) }.mapNotNull { pair ->
            val team = five(pair)
            val starts = count(if (follows) team - "Annie" else team, "start")
            if (starts < 2) return@mapNotNull null
            val reach = count(team, "reach")
            val possible = endings - pair.top - pair.jungle
            val losses = possible.filterTo(mutableSetOf()) { last ->
                val foe = opposing + order.third + order.fourth + last
                starts <= count(foe, "reset") && reach <= count(foe, "anchor")
            }
            Reply(pair, possible, losses)
        }
    }

    private fun response(i: Int, used: Set<String>): String =
        targets[i].takeUnless { it in used } ?: neutral.first { it !in used }

    private fun branches(third: String): Pair<Long, Set<Set<String>>> {
        // Group only after both policy bans. A neutral name never appears in any lane.
        var histories = 0L
        val groups = mutableSetOf<Set<String>>()
        for (a in free - third) {
            val b = response(0, setOf(third, a))
            for (c in free - third - a - b) {
                val d = response(1, setOf(third, a, b, c))
                groups.add(setOf(a, b, c, d).intersect(relevant))
                histories++
            }
        }
        return histories to groups
    }

    fun run() {
        require(targets.size == 2 && free.containsAll(targets) && free.containsAll(relevant))
        val openings = rows.filterKeys { it.startsWith("book-") }.mapValues { (_, names) ->
            names.chunked(2).map { Duo(it.first(), it.last()) }.toSet().also {
                require(it.size == 4 && cards.containsAll(it))
            }
        }
        require(openings.isNotEmpty())
        val survivors = openings.mapValues { (_, opening) -> (cards - opening).toMutableSet() }
        var histories = 0L
        var positions = 0L
        for ((third, group) in orders.entries.groupBy { it.key.third }) {
            val (count, bans) = branches(third)
            histories += count
            for ((order, endings) in group) {
                val all = replies(order, endings, false)
                val known = openings.mapValues { (_, four) -> all.filter { it.pair in four } }
                for (ban in bans) {
                    if (order.fourth in ban || endings.all { it in ban }) continue
                    positions++
                    for ((name, prepared) in known) {
                        if (prepared.none { it.works(ban) }) {
                            survivors.getValue(name).retainAll(all.filter { it.works(ban) }.map { it.pair }.toSet())
                        }
                    }
                }
            }
        }
        println("coverage\t${cards.size}\t${orders.size}\t$histories\t$positions")
        for ((name, solutions) in survivors) {
            println((listOf(name) + solutions.map { it.toString() }.sorted()).joinToString("\t"))
        }
        for ((name, moves) in rows.filterKeys { it.startsWith("line-") }) {
            require(moves.size == 6 && moves.toSet().size == 6 && free.containsAll(moves))
            val order = Order(moves.first(), moves.last())
            val bans = moves.subList(1, 5).toSet()
            val choices = replies(order, orders.getValue(order), true).filter { it.works(bans) }
            println((listOf(name) + choices.map { it.pair.toString() }.sorted()).joinToString("\t"))
        }
    }
}

fun main() {
    val rows = mutableMapOf<String, List<String>>()
    for (line in generateSequence(::readLine)) {
        val fields = line.split('\t')
        require(rows.put(fields.first(), fields.drop(1)) == null) { "Duplicate row" }
    }
    Board(rows).run()
}
