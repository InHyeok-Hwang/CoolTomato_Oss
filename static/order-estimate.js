(() => {
  const form = document.querySelector('[data-order-estimate]');
  const quantityInput = form?.querySelector('#quantity');
  const amountOutput = form?.querySelector('#estimated-amount');
  if (!form || !quantityInput || !amountOutput) return;

  const unitPrice = Number(form.dataset.unitPrice);
  const money = new Intl.NumberFormat('ko-KR', {
    style: 'currency',
    currency: 'KRW',
    maximumFractionDigits: 0,
  });

  function updateEstimate() {
    const rawQuantity = quantityInput.value.trim();
    if (!rawQuantity) {
      amountOutput.textContent = '수량을 입력하면 계산돼요.';
      return;
    }

    if (!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(rawQuantity)) {
      amountOutput.textContent = '숫자로 수량을 입력해 주세요.';
      return;
    }

    const quantity = Number(rawQuantity);
    const estimate = unitPrice * quantity;
    if (!Number.isFinite(quantity) || quantity <= 0 || !Number.isFinite(estimate)) {
      amountOutput.textContent = '0보다 큰 수량을 입력해 주세요.';
      return;
    }

    amountOutput.textContent = money.format(Math.round(estimate));
  }

  quantityInput.addEventListener('input', updateEstimate);
  updateEstimate();
})();
