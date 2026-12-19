import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

// Synthetic counterexamples for the order of decisions. Neither row sees the last pick.
class ReuseTest {
    private val pair = Duo("Top", "Jungle")
    private val endings = setOf("A", "B")
    private val reply = Reply(pair, endings, setOf("A"))

    @Test
    fun aDifferentPairPerEndingIsNotOneBlindReply() {
        val other = Reply(Duo("T2", "J2"), endings, setOf("B"))
        val options = listOf(reply, other)
        assertTrue(endings.all { last -> options.any { last !in it.losses } })
        assertFalse(options.any { it.works(emptySet()) })
    }

    @Test
    fun aBanMayEraseTheOnlyLoss() {
        assertTrue(reply.works(setOf("A")))
        assertFalse(reply.works(setOf("B")))
    }

    @Test
    fun neitherAnEmptyPoolNorABlockedPairPasses() {
        assertFalse(reply.works(endings))
        assertFalse(reply.works(setOf("A", "Top")))
        assertFalse(reply.works(setOf("A", "Jungle")))
    }

    @Test
    fun neutralNamesCannotChangeTheDecision() {
        val safe = Reply(pair, endings, emptySet())
        assertTrue(safe.works(setOf("Unrelated")))
        assertFalse(reply.works(setOf("Unrelated")))
    }
}
