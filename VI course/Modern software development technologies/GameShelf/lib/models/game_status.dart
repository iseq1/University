enum GameStatus {
  planned('В планах'),
  playing('В процессе'),
  completed('Пройдена'),
  paused('Отложена'),
  dropped('Заброшена');

  final String label;
  const GameStatus(this.label);
}
