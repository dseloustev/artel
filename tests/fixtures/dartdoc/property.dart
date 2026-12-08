/// A configurable upper limit for a result batch.
class BatchLimit {
  int _value = 20;

  /// Creates a limit of 20 results.
  BatchLimit();

  /// The maximum number of results, initially 20.
  ///
  /// Assigning a negative number throws an [ArgumentError] and preserves
  /// the previous limit. Zero is allowed.
  int get value => _value;

  set value(int value) {
    if (value < 0) {
      throw ArgumentError.value(value, 'value');
    }

    _value = value;
  }
}
