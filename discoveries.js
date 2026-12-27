// The secret entrances shown on selected character profiles.
// Keep the original discovery.html URL for Uncle Center.
export const discoveries = Object.freeze({
  X: { title: ['Did I even turn?', '回ったのかな？'], prop: 'compass', tool: ['compass', 'コンパス'] },
  U: {
    title: ['Will it fit?', 'ぴったり はいるかな？'], prop: 'glue', tool: ['glue', 'のり'],
    intro: ["Auntie Hug has room for a little friend. Can you help them find a home?", 'ぎゅーおばさんの すきまに、ちいさなおともだちを いれてあげよう。'],
    quote_ja: '「ここ、はいっていいよ！」',
    story: ['There is room for exactly one little square in my arms!', 'ひとマスだけ、あいているよ！'],
    activity: ['Find a home for the little square', 'ちいさなマスを いれてみよう']
  },
  W: {
    title: ['Which way shall we go?', 'どっちから いこうかな？'], prop: 'notebook', tool: ['notebook', 'ノート'],
    intro: ["Auntie Step is going to visit a little star. How many ways can she get there?", 'こつこつおばさんは、おほしさまに あいにいくよ。どんなみちが あるかな？'],
    quote_ja: '「いちだんずつで いいよ。」',
    story: ['One step at a time. There is more than one way to get there!', 'いっぽずつ。いろんなみちを ためしてみよう！'],
    activity: ['Walk to the star', 'おほしさままで あるこう']
  },
  F: {
    title: ['Find all my poses!', 'ぜんぶの ポーズを みつけよう！'], prop: 'protractor', tool: ['protractor', 'ぶんどき'],
    intro: ["Little Fidget cannot sit still. Turn and flip to find every different pose.", 'くねくねちゃんを くるっとまわしたり、ひっくりかえしたりしてみよう。'],
    quote_ja: '「こっちかな？ あ、やっぱりこっち！」',
    story: ['Sometimes the very first pose is just right, after trying all eight.', '8つのポーズを ためして、さいしょのポーズに もどることも あるよ。'],
    activity: ['Turn, flip and collect', 'くるっと、ひっくりかえそう']
  }
});

export function getDiscovery(id) {
  return Object.hasOwn(discoveries, id) ? discoveries[id] : null;
}
export function discoveryPath(id) {
  return id === 'X' ? 'discovery.html' : 'discovery.html#' + id;
}
export function discoveryToolPath(id, prop = null) {
  return 'toolbox.html' + (id === 'X' ? '' : '?from=' + id) + (prop ? '#' + prop : '');
}
