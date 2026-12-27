// The secret entrances shown on selected character profiles.
// Keep the original discovery.html URL for Uncle Center.
export const discoveries = Object.freeze({
  X: { title: ['Did I even turn?', '回ったのかな？'], props: [{id:'compass', name:['compass', 'コンパス']}] },
  U: {
    title: ['Will it fit?', 'ぴったり はいるかな？'], props: [{id:'ruler', name:['ruler', 'じょうぎ']}],
    intro: ["Auntie Hug has a little gap. How wide is it? Will her friend fit?", 'ぎゅーおばさんの すきまは どれくらい？ おともだちは ぴったり はいるかな？'],
    quote_ja: '「ここ、はいっていいよ！」',
    story: ["Let's use my ruler to see if the little square fits!", 'じょうぎで はかってみよう！'],
    activity: ['Find a home for the little square', 'ちいさなマスを いれてみよう']
  },
  W: {
    title: ['Which way shall we go?', 'どっちから いこうかな？'], props: [{id:'notebook', name:['notebook', 'ノート']}, {id:'pencil', name:['pencil', 'えんぴつ']}],
    intro: ["Auntie Step wants to visit a little star. Draw the routes in her notebook. Who might be hiding in the shapes?", 'こつこつおばさんは、おほしさまに あいにいくよ。みちを ノートに かいて、かくれている なかまを みつけよう！'],
    quote_ja: '「いちだんずつで いいよ。」',
    story: ["I'll draw each step with my pencil so we can compare our routes.", 'えんぴつで あるいたみちを かいて、くらべてみよう！'],
    activity: ['Walk to the star', 'おほしさままで あるこう']
  },
  F: {
    title: ['Find all my poses!', 'ぜんぶの ポーズを みつけよう！'], props: [{id:'protractor', name:['protractor', 'ぶんどき']}],
    intro: ["Little Fidget cannot sit still. Use the angle guide to turn 90° at a time, then try the other side.", 'くねくねちゃんを 90どずつ まわしてみよう。うらがえすと どうなるかな？'],
    quote_ja: '「こっちかな？ あ、やっぱりこっち！」',
    story: ['My protractor helps me measure each quarter turn.', 'ぶんどきで、どれだけ まわったか はかれるよ！'],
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
