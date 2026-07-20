namespace IconFont.Maui.FluentIcons.UnitTests;

// Sample test to prove project configuration allows unit testing.
public class FluentIconsGlyphTests
{
    [Fact]
    public void FluentIconsRegular_KnownGlyph_MapsToExpectedUnicode()
    {
        Assert.Equal("", FluentIconsRegular.AccessTime20);
    }

    [Fact]
    public void FluentIconsRegular_FontFamily_IsFluentIcons()
    {
        Assert.Equal("FluentIcons", FluentIconsRegular.FontFamily);
    }
}
