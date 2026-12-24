package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

private const val HOME = "https://autodo.example-tailnet.ts.net"

class NewsTest {
    private val map = mutableMapOf<String, String>()
    private val saved = Saved(object : Store {
        override fun get(key: String) = map[key]
        override fun put(values: Map<String, String?>) {
            map.clear()
            values.forEach { (k, v) -> if (v != null) map[k] = v }
        }
    })

    private fun waiting(vararg marks: String) = News.Answer.Waiting(marks.toSet())

    @Spec("APP-009.a")
    @Test
    fun `a new mark is news, with the number that waits`() {
        val next = News.next(News.Seen(setOf("a1")), waiting("a1", "b2"))
        assertEquals(News.Show.Things(2), next.show)
        assertEquals(News.Seen(setOf("a1", "b2")), next.seen)
        // One done and one new is news too, though the number is the same.
        assertEquals(News.Show.Things(2), News.next(next.seen, waiting("b2", "c3")).show)
    }

    @Spec("APP-009.a")
    @Test
    fun `what waited already when notifications went on is no news`() {
        val first = News.next(News.Seen(), waiting("a1", "b2"))
        assertEquals(News.Show.Same, first.show)
        assertEquals(News.Show.Things(3), News.next(first.seen, waiting("a1", "b2", "c3")).show)
        val none = News.next(News.Seen(), waiting())
        assertEquals(News.Show.Things(1), News.next(none.seen, waiting("a1")).show)
    }

    @Spec("APP-009.b")
    @Test
    fun `the same things or fewer are no news, and none takes the notification away`() {
        val seen = News.Seen(setOf("a1", "b2"))
        assertEquals(News.Show.Same, News.next(seen, waiting("a1", "b2")).show)
        assertEquals(News.Show.Same, News.next(seen, waiting("b2")).show)
        assertEquals(News.Show.Nothing, News.next(seen, waiting()).show)
    }

    @Spec("APP-009.c")
    @Test
    fun `locked is said once, and goes away once it is unlocked`() {
        val seen = News.Seen(setOf("a1"))
        val locked = News.next(seen, News.Answer.Locked)
        assertEquals(News.Show.Locked, locked.show)
        val again = News.next(locked.seen, News.Answer.Locked)
        assertEquals(News.Show.Same, again.show)
        assertEquals(News.Show.Nothing, News.next(again.seen, waiting("a1")).show)
        assertEquals(News.Show.Things(2), News.next(again.seen, waiting("a1", "b2")).show)
        assertEquals(News.Show.Locked, News.next(News.next(again.seen, waiting("a1")).seen, News.Answer.Locked).show)
    }

    @Spec("APP-009.d")
    @Test
    fun `no answer changes nothing`() {
        val seen = News.Seen(setOf("a1"), locked = true)
        assertEquals(News.Next(seen, News.Show.Same), News.next(seen, News.Answer.None))
        for (answer in listOf(News.answer(502, ""), News.answer(200, "<html>"), News.answer(303, ""))) {
            assertEquals(News.Answer.None, answer)
        }
    }

    @Spec("APP-009.e")
    @Test
    fun `removed in autodo turns notifications off`() {
        assertEquals(News.Answer.Removed, News.answer(401, """{"error":{"code":"unknown_phone"}}"""))
        assertEquals(News.Show.Off, News.next(News.Seen(setOf("a1")), News.Answer.Removed).show)
        saved.connect(Target(HOME, null), null)
        assertTrue(saved.newsOn(HOME, "phone-1", "secret"))
        saved.newsOff()
        assertNull(saved.newsKey)
        assertEquals(Notices.OFF, Notices.of(saved.newsKey != null, true))
        assertEquals(HOME, saved.target?.origin)
    }

    @Spec("APP-009.b")
    @Test
    fun `autodo's answers are read`() {
        assertEquals(waiting("a1", "0f"), News.answer(200, """{"locked": false, "waiting": 2, "marks": ["a1", "0f"]}"""))
        assertEquals(waiting(), News.answer(200, """{"locked":false,"waiting":0,"marks":[]}"""))
        assertEquals(News.Answer.Locked, News.answer(200, """{"locked":true,"waiting":0,"marks":[]}"""))
        assertEquals("phone-1" to "k_-1", News.added("""{"id":"phone-1","key":"k_-1"}"""))
        assertEquals("""{"name":"Pixel 8 x"}""", News.newPhone("Pixel 8\" \\x"))
    }

    @Spec("APP-009.f")
    @Test
    fun `Android's question comes once, after the login`() {
        assertFalse(News.asksNow(HOME, "$HOME/login?next=/", asked = false, androidAsks = true))
        assertFalse(News.asksNow(HOME, "$HOME/setup", asked = false, androidAsks = true))
        assertFalse(News.asksNow(HOME, "https://example.com/", asked = false, androidAsks = true))
        assertTrue(News.asksNow(HOME, "$HOME/", asked = false, androidAsks = true))
        assertFalse(News.asksNow(HOME, "$HOME/", asked = false, androidAsks = false))
        saved.connect(Target(HOME, null), null)
        assertFalse(saved.asked)
        saved.rememberAsked()
        assertTrue(saved.asked)
        assertNull("saying no registers nothing", saved.newsKey)
        assertFalse(News.asksNow(HOME, "$HOME/", saved.asked, androidAsks = true))
    }

    @Spec("APP-009.g")
    @Test
    fun `another address forgets the key and the marks`() {
        saved.connect(Target(HOME, null), null)
        saved.newsOn(HOME, "phone-1", "secret")
        assertTrue(saved.remember("secret", News.Seen(setOf("a1", "b2"), locked = true), 5))
        assertEquals(News.Seen(setOf("a1", "b2"), locked = true), saved.seen)
        assertEquals(5L, saved.answeredAt)
        saved.connect(Target(HOME, null), null)
        assertEquals("the same address keeps them", "secret", saved.newsKey)

        saved.connect(Target("https://autodo-home.local", null), null)
        assertNull(saved.newsKey)
        assertEquals(News.Seen(), saved.seen)
        // An answer or a key of the old address that comes in late is not kept.
        assertFalse(saved.remember("secret", News.Seen(setOf("a1")), 6))
        assertFalse(saved.newsOn(HOME, "phone-1", "secret"))
        assertEquals(setOf("origin"), map.keys)
    }
}
