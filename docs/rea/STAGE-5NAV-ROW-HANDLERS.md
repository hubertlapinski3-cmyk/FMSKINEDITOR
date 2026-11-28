| type | signature |
|---|---|
| SI.Bindable.SIDropdown | `Void AddHistoryChoiceOnSelectionChanged(TypedValue choice)` |
| SI.Bindable.SIDropdown | `Void ClearCommittedSelection()` |
| SI.Bindable.SIDropdown | `Void DecrementSelectedIndex()` |
| SI.Bindable.SIDropdown | `static Nullable`1 FindRowParameter(VisualElement element, String rowParamName)` |
| SI.Bindable.SIDropdown | `Int32 FindSelectedIndex(TypedValue value)` |
| SI.Bindable.SIDropdown | `static TypedValue GetChoiceSelectionValue(TypedValue choice)` |
| SI.Bindable.SIDropdown | `List`1 GroupChoicesWithPreviouslySelected(List`1 choices)` |
| SI.Bindable.SIDropdown | `Void HandleClick(EventBase eventBase)` |
| SI.Bindable.SIDropdown | `Void HandleDropdownSelection(ChangeDropdownSelectionEvent selectionEvent)` |
| SI.Bindable.SIDropdown | `Void IncrementSelectedIndex()` |
| SI.Bindable.SIDropdown | `Boolean IsSelectedChoice(TypedValue choice)` |
| SI.Bindable.SIDropdown | `Boolean IsSelectionResolvedToChoice()` |
| SI.Bindable.SIDropdown | `Void OnBoundSelectionValueChanged(Key _, TypedValue value)` |
| SI.Bindable.SIDropdown | `Void OnClickedOrSubmitted(EventBase evt)` |
| SI.Bindable.SIDropdown | `Void OnClickRoot(ClickEvent evt)` |
| SI.Bindable.SIDropdown | `Void OnSelectionChangedInternal(IReadOnlyList`1 selection)` |
| SI.Bindable.SIDropdown | `Void OnSelectionChangedInternal(Int32 selection)` |
| SI.Bindable.SIDropdown | `Void ProcessSelectionEvents()` |
| SI.Bindable.SIDropdown | `Void RaiseSelectionChanged()` |
| SI.Bindable.SIDropdown | `Void RecordCommittedSelection(TypedValue leaf)` |
| SI.Bindable.SIDropdown | `Void RefreshSelectedValueAndIndex()` |
| SI.Bindable.SIDropdown | `Void RememberSelection(TypedValue value)` |
| SI.Bindable.SIDropdown | `static Boolean RowParameterAccepts(Parameter parameter, TypedValue value)` |
| SI.Bindable.SIDropdown | `Void SetChoicesAndSelectedIndex(List`1 choices, Int32 selectedIndex)` |
| SI.Bindable.SIDropdown | `Void SetChoicesAndSelection(List`1 choices, TypedValue selection)` |
| SI.Bindable.SIDropdown | `Boolean SetSelectedValue(TypedValue value)` |
| SI.Bindable.SIDropdown | `Boolean SetSelectedValueByIndex()` |
| SI.Bindable.SIDropdown | `Void SetSelectionAndPersist(TypedValue value)` |
| SI.Bindable.SIDropdown | `Void SetSelectionBindings()` |
| SI.Bindable.SIDropdown | `Void TriggerSelectionEvent(Int32 index)` |
| SI.Bindable.SIDropdown | `Boolean TryApplyPersistedSelection()` |
| SI.Bindable.SIDropdown | `Boolean TryFindSelectedOrClosestIndex(TypedValue value, ref Int32 returnIndex, ref Int64 closestValue)` |
| SI.Bindable.SIDropdown | `Boolean TryRestoreCommittedSelection()` |
| SI.Bindable.SIDropdown | `Boolean TrySelectChoiceByValue(TypedValue value)` |
| SI.Bindable.SIDropdown | `Void TrySetSelectedValue(TypedValue value)` |
| SI.Bindable.SIDropdown | `Void TrySetSelectedValueNested(TypedValue value)` |
| SI.Bindable.SIDropdown | `Boolean TryToInitialiseSelection(Int32 selectedIndex, List`1 choices)` |
| SI.Bindable.SIDropdown | `Void UpdateDropdownSelectionBinding(TypedValue value)` |
| SI.Bindable.SIDropdown | `Void UpdatePersistedSelection()` |
| SI.Bindable.SIDropdown | `Void UpdateSelectionPath(Int32 depth, Int32 index)` |
| SI.Bindable.SIDropdown | accessors/lambdas matching, not listed: 130 |
| SI.Bindable.DropdownRow | accessors/lambdas matching, not listed: 0 |
| SI.Bindable.StreamedDropdownList | `Boolean CompareBoundItem(TypedValue oldValue, Int32 index)` |
| SI.Bindable.StreamedDropdownList | `VisualElement GetActiveRowContent(Int32 index)` |
| SI.Bindable.StreamedDropdownList | `Void OnBindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedDropdownList | `VisualElement OnMakeItem()` |
| SI.Bindable.StreamedDropdownList | `Void OnUnbindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedDropdownList | accessors/lambdas matching, not listed: 1 |
| SI.Bindable.StreamedObjectList | `Boolean CompareBoundItem(TypedValue oldValue, Int32 index)` |
| SI.Bindable.StreamedObjectList | `Boolean HasBoundItemChanged(Key key, Int32 index)` |
| SI.Bindable.StreamedObjectList | `Void OnBindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedObjectList | `VisualElement OnMakeItem()` |
| SI.Bindable.StreamedObjectList | `Void OnRebindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedObjectList | `Void OnUnbindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedObjectList | accessors/lambdas matching, not listed: 22 |
| SI.Bindable.StreamedListView | `Void ApplyRowEnabledToBoundRow(Int32 sourceIndex, Boolean enabled)` |
| SI.Bindable.StreamedListView | `Void ApplyRowEnabledVisuals(VisualElement row, Int32 viewIndex, Boolean enabled)` |
| SI.Bindable.StreamedListView | `Boolean AreAllRowsPresent(TypedValue selection)` |
| SI.Bindable.StreamedListView | `Void BindRowEnabledStates()` |
| SI.Bindable.StreamedListView | `static Object BoxedRowIndex(Int32 index)` |
| SI.Bindable.StreamedListView | `Void CacheSelectionForReSort()` |
| SI.Bindable.StreamedListView | `Void CancelDeselectDisabledRows()` |
| SI.Bindable.StreamedListView | `Boolean CanWritePersistedSelection(ref Persistence persistence)` |
| SI.Bindable.StreamedListView | `Void ClearCachedSelection()` |
| SI.Bindable.StreamedListView | `Void ClearListSelectionWithoutNotify()` |
| SI.Bindable.StreamedListView | `Void ClearSelection()` |
| SI.Bindable.StreamedListView | `Void DeselectDisabledRows()` |
| SI.Bindable.StreamedListView | `static Int32 FindPersistedItems(Int32 itemCount, Func`2 itemIdentityAt, IReadOnlyList`1 selectedIdentities, String extraIdentity, List`1 selectedIndices)` |
| SI.Bindable.StreamedListView | `Object GetItemFromSource(Int32 sourceIndex)` |
| SI.Bindable.StreamedListView | `Object GetItemFromView(Int32 viewIndex)` |
| SI.Bindable.StreamedListView | `TypedValue GetSelectedItem()` |
| SI.Bindable.StreamedListView | `List`1 GetSelectedItems()` |
| SI.Bindable.StreamedListView | `Boolean IsItemSelectable(Int32 viewIndex)` |
| SI.Bindable.StreamedListView | `static Boolean IsRowDisabled(VisualElement row)` |
| SI.Bindable.StreamedListView | `Boolean IsSameItem(Object previous, Object current)` |
| SI.Bindable.StreamedListView | `Boolean IsSameSelectedItem(TypedValue previous, TypedValue current)` |
| SI.Bindable.StreamedListView | `Void OnAddItemInternal(Object item, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnBindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnBindItemInternal(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnDestroyItem(VisualElement element)` |
| SI.Bindable.StreamedListView | `Void OnFirstRowRealised()` |
| SI.Bindable.StreamedListView | `VisualElement OnMakeItem()` |
| SI.Bindable.StreamedListView | `VisualElement OnMakeItemInternal()` |
| SI.Bindable.StreamedListView | `Void OnMoveItemInternal(Int32 from, Int32 to)` |
| SI.Bindable.StreamedListView | `Void OnPersistedSelectionRestored(IReadOnlyList`1 selectedIndices, Int32 restoreItemIndex)` |
| SI.Bindable.StreamedListView | `Void OnRebindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnRebindItemInternal(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnRemoveItemInternal(Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnRowEnabledBindingChanged(Key _, TypedValue value, Object arg)` |
| SI.Bindable.StreamedListView | `Void OnRowFocusChanged(VisualElement element, Boolean focused)` |
| SI.Bindable.StreamedListView | `Void OnRowPointerLeave(PointerLeaveEvent evt)` |
| SI.Bindable.StreamedListView | `Void OnSelectAllInputAction(CallbackContext context)` |
| SI.Bindable.StreamedListView | `Void OnSelectedItemsBindingValueChanged(Key key, TypedValue value)` |
| SI.Bindable.StreamedListView | `Void OnSelectionChangedInternal(IReadOnlySelection`1 selection)` |
| SI.Bindable.StreamedListView | `Void OnSelectionRestored()` |
| SI.Bindable.StreamedListView | `Void OnUnbindItem(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void OnUnbindItemInternal(VisualElement element, Int32 index)` |
| SI.Bindable.StreamedListView | `Void QueueDeselectDisabledRows()` |
| SI.Bindable.StreamedListView | `String ReadPersistedRestoreItemIdentity(Persistence persistence)` |
| SI.Bindable.StreamedListView | `List`1 ReadPersistedSelectedIdentities(Persistence persistence)` |
| SI.Bindable.StreamedListView | `Void RearmDefaultSelection()` |
| SI.Bindable.StreamedListView | `Void RequestDefaultSelection()` |
| SI.Bindable.StreamedListView | `Void ResetRowEnabledVisuals(VisualElement row, Int32 viewIndex)` |
| SI.Bindable.StreamedListView | `Void ResetSelectionForListChange(IList previousData)` |
| SI.Bindable.StreamedListView | `Void ScrollToSelectionOrFirst()` |
| SI.Bindable.StreamedListView | `Void SetListSelection(Int32 value)` |
| SI.Bindable.StreamedListView | `Void SetListSelectionWithoutNotify(Int32 value)` |
| SI.Bindable.StreamedListView | `Void SetRowInteractable(VisualElement row, Boolean interactable)` |
| SI.Bindable.StreamedListView | `Void SetSelectedItemsBinding(TypedValue value)` |
| SI.Bindable.StreamedListView | `Int32 SourceIndexOfSelectedItem(TypedValue item)` |
| SI.Bindable.StreamedListView | `Void SyncRowEnabledVisuals(VisualElement row, Int32 viewIndex)` |
| SI.Bindable.StreamedListView | `Void TryApplyDefaultSelection()` |
| SI.Bindable.StreamedListView | `Void TryCommitClamp()` |
| SI.Bindable.StreamedListView | `Boolean TryGetItemFromView(Int32 viewIndex, ref Object item)` |
| SI.Bindable.StreamedListView | `static Boolean TryGetPersistentItemIdentity(Object item, ref String identity)` |
| SI.Bindable.StreamedListView | `Boolean TryRestoreCachedSelection()` |
| SI.Bindable.StreamedListView | `Void TryRestorePersistedSelection()` |
| SI.Bindable.StreamedListView | `Void TryWritePersistedSelection(IReadOnlySelection`1 selection)` |
| SI.Bindable.StreamedListView | `Void UnbindRowEnabledStates()` |
| SI.Bindable.StreamedListView | `Void UpdateSelectedItems(TypedValue selection)` |
| SI.Bindable.StreamedListView | `String ViewItemIdentity(Int32 viewIndex)` |
| SI.Bindable.StreamedListView | `Void WritePreviewItemFallback()` |
| SI.Bindable.StreamedListView | `Void WriteSelectedItemsBinding()` |
| SI.Bindable.StreamedListView | accessors/lambdas matching, not listed: 98 |
| SI.Bindable.DiggableVisualElement | accessors/lambdas matching, not listed: 0 |
| SI.UI.DiggableVisualElementBase | accessors/lambdas matching, not listed: 0 |
| SI.UI.NavigatableVisualElement | `Void OnClickedOrSubmitted(EventBase evt)` |
| SI.UI.NavigatableVisualElement | `Void RegisterToClickSubmitEvent()` |
| SI.UI.NavigatableVisualElement | `Void Submit()` |
| SI.UI.NavigatableVisualElement | `Void UnregisterToClickSubmitEvent()` |
| SI.UI.NavigatableVisualElement | accessors/lambdas matching, not listed: 13 |

Not found in the il2cpp evidence: none (every listed method is in the metadata record)
