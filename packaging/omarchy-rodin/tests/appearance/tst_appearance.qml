import QtQuick
import QtTest
import "."

TestCase {
    name: "AppearanceCurrent"
    when: windowShown
    visible: true
    width: 320; height: 400
    Prepared { id: screen; width: 320; height: 400 }
    readonly property var stocked: ({path: "/fixture/theme/papel.png", name: "papel.png", url: "file:///fixture/theme/papel.png?v=44"})
    readonly property var custom: ({path: "/fixture/my/papel.png", name: "papel.png", url: "file:///fixture/my/papel.png?v=9", choices: [stocked]})
    function init() {
        MobileTheme.wallpaperSet = [];
        MobileTheme.fontFamily = "Minha fonte";
        MobileTheme.state = {wallpaper: custom};
        screen.installedFonts = [];
        screen.activePicker = "font";
        screen.refreshCards();
    }
    function test_external_not_a_catalog_item() {
        compare(screen.wallpaperCards.length,2);
        compare(screen.wallpaperCards[0].url,custom.url);
        compare(screen.wallpaperCards[0].argument,"");
        compare(screen.wallpaperCards[0].label,"papel.png · Atual");
        compare(screen.wallpaperCards[1].label,"papel.png");
        compare(screen.indexOfId(screen.wallpaperCards,screen.wallKey(custom)),0);
        screen.applyWallpaper(custom.path);
        screen.applyWallpaper("/unknown.png");
        compare(MobileTheme.wallpaperSet.length,0);
        screen.applyWallpaper(stocked.path);
        compare(MobileTheme.wallpaperSet.length,1);
        compare(MobileTheme.wallpaperSet[0],stocked.path);
    }
    function test_open_real_picker_with_second_choice_applied() {
        const second={path:"/fixture/other.png",name:"other.png",url:"file:///fixture/other.png"};
        MobileTheme.state={wallpaper:{path:second.path,name:second.name,url:second.url,choices:[stocked,second]}};
        screen.openPicker("wallpaper");
        compare(screen.selectedWall,1);
        compare(screen.wallpaperCards[1].label,"other.png · Atual");
        compare(MobileTheme.wallpaperSet.length,0);
    }
    function test_state_changed_while_open() {
        MobileTheme.state = {wallpaper: ({url: custom.url, path: custom.path, name:"novo nome", choices: []})};
        screen.refreshCards();
        compare(screen.wallpaperCards.length,1);
        compare(screen.wallpaperCards[0].label,"novo nome · Atual");
        screen.applyWallpaper(stocked.path);
        compare(MobileTheme.wallpaperSet.length,0);
    }
    function test_no_image_is_not_an_image() {
        compare(screen.wallTitle({}),"Cor do tema");
        compare(screen.wallTitle({url:custom.url}),"Imagem atual");
        compare(screen.wallTitle(custom),"papel.png");
        MobileTheme.state={wallpaper:{choices:[]}};
        screen.refreshCards();
        compare(screen.wallpaperCards.length,0);
    }
    function test_watched_font_changes_after_fonts_helper() {
        screen.installedFonts = ["A", "A", "B"];
        compare(screen.fonts.join("|"),"Minha fonte|A|B");
        MobileTheme.fontFamily = "Família nova";
        tryCompare(screen, "fonts", ["Família nova", "A", "B"]);
        MobileTheme.fontFamily = "B";
        tryCompare(screen, "fonts", ["B", "A"]);
    }
    function test_long_current_font_label_fits() {
        MobileTheme.fontFamily = "Fonte de demonstração para o visualizador de alto contraste · edição compacta estendida";
        let list = screen.fontView;
        tryVerify(()=>list.itemAtIndex(0) !== null);
        let card = list.itemAtIndex(0), title=card.children[0], badge=card.children[1];
        tryCompare(title,"text",MobileTheme.fontFamily);
        compare(badge.text,"Atual");
        verify(badge.visible);
        verify(title.truncated);
        verify(title.x+title.width+9 <= badge.x);
        verify(badge.x+badge.width<=screen.width);
    }
}
